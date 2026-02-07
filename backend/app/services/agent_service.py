"""
Agent Service - Orchestrates the complete agentic workflow.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import structlog

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user import User
from app.models.email import Email
from app.models.classification import Classification
from app.models.action import AgentAction, ActionType, ActionStatus
from app.models.automation_rule import AutomationRule
from app.models.audit_log import AuditLog, AuditEventType

from app.ml.pipeline import get_ml_pipeline
from app.agents.decision_engine import get_decision_engine
from app.agents.action_executor import ActionExecutor
from app.agents.confidence_scorer import get_confidence_scorer
from app.agents.rules_engine import get_rules_engine

logger = structlog.get_logger()


class AgentService:
    """
    Orchestrates the complete agentic workflow for email processing.
    """
    
    def __init__(self, user: User, db: AsyncSession):
        self.user = user
        self.db = db
        self.ml_pipeline = get_ml_pipeline()
        self.decision_engine = get_decision_engine()
        self.confidence_scorer = get_confidence_scorer()
        self.rules_engine = get_rules_engine()
        self.action_executor = ActionExecutor(user)
    
    async def process_email(
        self,
        email: Email,
        auto_execute: bool = False
    ) -> Dict[str, Any]:
        """
        Process an email through the complete agent pipeline.
        
        Args:
            email: Email to process
            auto_execute: Whether to auto-execute safe actions
            
        Returns:
            Processing result with classification, decision, and actions
        """
        logger.info("Agent processing email", email_id=email.id)
        
        # Step 1: Run ML Pipeline
        ml_result = await self.ml_pipeline.process_email(
            email_id=email.id,
            subject=email.subject or "",
            body=email.body_text or "",
            from_email=email.from_email,
            from_name=email.from_name or "",
            to_emails=email.to_emails or []
        )
        
        # Step 2: Save classification
        classification = await self._save_classification(email.id, ml_result)
        
        # Step 3: Check automation rules
        rules = await self._get_user_rules()
        matched_rules = self.rules_engine.evaluate_rules(email, classification, rules)
        
        # Step 4: Make decision
        user_settings = {
            'auto_reply_enabled': self.user.auto_reply_enabled,
            'auto_label_enabled': self.user.auto_label_enabled,
            'auto_archive_spam': self.user.auto_archive_spam
        }
        
        decision = await self.decision_engine.decide(
            email_data={
                'id': email.id,
                'subject': email.subject,
                'body_text': email.body_text,
                'from_email': email.from_email,
                'from_name': email.from_name
            },
            classification={
                'category': ml_result.get('category'),
                'confidence': ml_result.get('confidence'),
                'urgency_score': ml_result.get('urgency_score'),
                'primary_intent': ml_result.get('primary_intent'),
                'sentiment': ml_result.get('sentiment'),
                'extracted_actions': ml_result.get('extracted_actions', []),
                'extracted_entities': ml_result.get('extracted_entities', {})
            },
            user_settings=user_settings
        )
        
        # Step 5: Calculate confidence
        confidence = self.confidence_scorer.calculate_confidence(
            classification_confidence=ml_result.get('confidence', 0.5),
            intent_confidence=ml_result.get('intent_confidence', 0.5),
            action_confidence=decision.get('confidence', 0.5),
            historical_success_rate=0.7,  # Would come from historical data
            rule_match_score=matched_rules[0][1] if matched_rules else 0.0
        )
        
        # Step 6: Assess risk
        risk = self.confidence_scorer.assess_risk(
            action_type=decision.get('primary_action'),
            confidence=confidence,
            email_category=ml_result.get('category', 'informational')
        )
        
        # Step 7: Create action record
        action = await self._create_action(
            email=email,
            decision=decision,
            confidence=confidence,
            risk=risk,
            matched_rules=matched_rules
        )
        
        # Step 8: Auto-execute if appropriate
        executed = False
        execution_result = None
        
        if auto_execute and self.decision_engine.should_auto_execute(decision, user_settings):
            try:
                execution_result = await self.execute_action(action, email)
                executed = True
            except Exception as e:
                logger.error(f"Auto-execution failed: {e}")
        
        # Step 9: Log audit
        await self._log_audit(
            event_type=AuditEventType.AGENT_DECISION,
            resource_type='email',
            resource_id=email.id,
            data={
                'decision': decision.get('primary_action'),
                'confidence': confidence.get('overall_confidence'),
                'executed': executed
            }
        )
        
        return {
            'email_id': email.id,
            'classification': {
                'category': ml_result.get('category'),
                'confidence': ml_result.get('confidence'),
                'urgency_score': ml_result.get('urgency_score'),
                'primary_intent': ml_result.get('primary_intent')
            },
            'decision': decision,
            'confidence': confidence,
            'risk': risk,
            'action': {
                'id': action.id,
                'type': action.action_type,
                'status': action.status,
                'requires_approval': risk.get('requires_approval', True)
            },
            'matched_rules': [
                {'rule_id': r.id, 'rule_name': r.name, 'score': s}
                for r, s in matched_rules
            ],
            'executed': executed,
            'execution_result': execution_result
        }
    
    async def execute_action(
        self,
        action: AgentAction,
        email: Email
    ) -> Dict[str, Any]:
        """Execute an action."""
        try:
            result = await self.action_executor.execute(action, email)
            
            # Update action status
            action.status = ActionStatus.EXECUTED.value
            action.executed_at = datetime.utcnow()
            action.execution_result = result.get('result')
            action.rollback_data = result.get('rollback_data')
            
            await self.db.commit()
            
            # Log audit
            await self._log_audit(
                event_type=AuditEventType.AGENT_ACTION_EXECUTED,
                resource_type='action',
                resource_id=action.id,
                data={'result': result}
            )
            
            return result
            
        except Exception as e:
            action.status = ActionStatus.FAILED.value
            action.execution_result = {'error': str(e)}
            await self.db.commit()
            
            await self._log_audit(
                event_type=AuditEventType.AGENT_ACTION_FAILED,
                resource_type='action',
                resource_id=action.id,
                data={'error': str(e)}
            )
            
            raise
    
    async def rollback_action(
        self,
        action: AgentAction,
        reason: str
    ) -> Dict[str, Any]:
        """Rollback a previously executed action."""
        if action.status != ActionStatus.EXECUTED.value:
            raise ValueError("Can only rollback executed actions")
        
        if not action.is_reversible:
            raise ValueError("This action is not reversible")
        
        result = await self.action_executor.rollback(action)
        
        action.status = ActionStatus.ROLLED_BACK.value
        action.rolled_back_at = datetime.utcnow()
        action.rollback_reason = reason
        
        await self.db.commit()
        
        await self._log_audit(
            event_type=AuditEventType.AGENT_ACTION_ROLLED_BACK,
            resource_type='action',
            resource_id=action.id,
            data={'reason': reason, 'result': result}
        )
        
        return result
    
    async def approve_action(
        self,
        action: AgentAction,
        modified_params: Dict = None
    ) -> Dict[str, Any]:
        """Approve a pending action for execution."""
        if action.status != ActionStatus.PENDING.value:
            raise ValueError("Can only approve pending actions")
        
        action.status = ActionStatus.APPROVED.value
        
        if modified_params:
            action.action_params = {**action.action_params, **modified_params}
        
        await self.db.commit()
        
        # Get email and execute
        email_result = await self.db.execute(
            select(Email).where(Email.id == action.email_id)
        )
        email = email_result.scalar_one()
        
        return await self.execute_action(action, email)
    
    async def reject_action(
        self,
        action: AgentAction,
        reason: str
    ) -> Dict[str, Any]:
        """Reject a pending action."""
        if action.status != ActionStatus.PENDING.value:
            raise ValueError("Can only reject pending actions")
        
        action.status = ActionStatus.REJECTED.value
        action.execution_result = {'rejection_reason': reason}
        
        await self.db.commit()
        
        return {'status': 'rejected', 'reason': reason}
    
    async def _save_classification(
        self,
        email_id: int,
        ml_result: Dict
    ) -> Classification:
        """Save or update classification."""
        result = await self.db.execute(
            select(Classification).where(Classification.email_id == email_id)
        )
        classification = result.scalar_one_or_none()
        
        if classification:
            classification.category = ml_result.get('category')
            classification.confidence = ml_result.get('confidence')
            classification.category_scores = ml_result.get('category_scores', {})
            classification.extracted_entities = ml_result.get('extracted_entities', {})
            classification.primary_intent = ml_result.get('primary_intent')
            classification.intent_confidence = ml_result.get('intent_confidence')
            classification.extracted_actions = ml_result.get('extracted_actions', [])
            classification.urgency_score = ml_result.get('urgency_score', 0.5)
            classification.priority_score = ml_result.get('priority_score', 0.5)
            classification.sentiment = ml_result.get('sentiment')
            classification.sentiment_score = ml_result.get('sentiment_score')
            classification.key_phrases = ml_result.get('key_phrases', [])
            classification.model_version = ml_result.get('model_version')
            classification.processing_time_ms = ml_result.get('processing_time_ms')
        else:
            classification = Classification(
                email_id=email_id,
                category=ml_result.get('category', 'informational'),
                confidence=ml_result.get('confidence', 0.5),
                category_scores=ml_result.get('category_scores', {}),
                extracted_entities=ml_result.get('extracted_entities', {}),
                primary_intent=ml_result.get('primary_intent'),
                intent_confidence=ml_result.get('intent_confidence'),
                extracted_actions=ml_result.get('extracted_actions', []),
                urgency_score=ml_result.get('urgency_score', 0.5),
                priority_score=ml_result.get('priority_score', 0.5),
                sentiment=ml_result.get('sentiment'),
                sentiment_score=ml_result.get('sentiment_score'),
                key_phrases=ml_result.get('key_phrases', []),
                model_version=ml_result.get('model_version'),
                processing_time_ms=ml_result.get('processing_time_ms')
            )
            self.db.add(classification)
        
        await self.db.commit()
        await self.db.refresh(classification)
        
        return classification
    
    async def _get_user_rules(self) -> List[AutomationRule]:
        """Get all enabled automation rules for user."""
        result = await self.db.execute(
            select(AutomationRule).where(
                AutomationRule.user_id == self.user.id,
                AutomationRule.is_enabled == True
            ).order_by(AutomationRule.priority.desc())
        )
        return result.scalars().all()
    
    async def _create_action(
        self,
        email: Email,
        decision: Dict,
        confidence: Dict,
        risk: Dict,
        matched_rules: List
    ) -> AgentAction:
        """Create action record."""
        action = AgentAction(
            email_id=email.id,
            user_id=self.user.id,
            action_type=decision.get('primary_action', 'no_action'),
            status=ActionStatus.PENDING.value,
            decision_reasoning=decision.get('reasoning'),
            confidence=confidence.get('overall_confidence', 0.5),
            action_params=decision.get('action_params', {}),
            is_reversible=decision.get('primary_action') not in ['delete', 'auto_reply'],
            triggered_by_rule_id=matched_rules[0][0].id if matched_rules else None
        )
        
        self.db.add(action)
        await self.db.commit()
        await self.db.refresh(action)
        
        return action
    
    async def _log_audit(
        self,
        event_type: AuditEventType,
        resource_type: str,
        resource_id: int,
        data: Dict
    ):
        """Log audit event."""
        audit = AuditLog(
            user_id=self.user.id,
            event_type=event_type.value,
            resource_type=resource_type,
            resource_id=resource_id,
            event_data=data
        )
        self.db.add(audit)
        await self.db.commit()

