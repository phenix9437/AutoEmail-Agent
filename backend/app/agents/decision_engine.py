"""
Agentic Decision Engine - Core decision-making logic for email handling.
Determines what action to take based on classification, intent, and rules.
"""
import json
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import structlog
from openai import AsyncOpenAI

from app.core.config import settings
from app.models.action import ActionType, ActionStatus
from app.models.classification import Classification, EmailCategory

logger = structlog.get_logger()


DECISION_PROMPT = """You are an intelligent email agent assistant. Based on the email analysis below, decide what action(s) to take.

Email Information:
- From: {from_email} ({from_name})
- Subject: {subject}
- Category: {category} (confidence: {confidence:.2f})
- Urgency: {urgency_score:.2f}
- Primary Intent: {primary_intent}
- Sentiment: {sentiment}
- Action Items: {action_items}
- Key Entities: People: {people}, Dates: {dates}

User Settings:
- Auto-reply enabled: {auto_reply_enabled}
- Auto-label enabled: {auto_label_enabled}
- Auto-archive spam: {auto_archive_spam}

Available Actions:
1. auto_reply - Send an automatic reply (for simple acknowledgments, out-of-office, etc.)
2. draft_reply - Create a draft reply for user review
3. schedule_meeting - Schedule a calendar meeting (if meeting-related)
4. create_task - Create a task from action items
5. label - Apply labels to organize the email
6. archive - Archive the email
7. delete - Move to trash (for spam)
8. mark_read - Mark as read
9. star - Star important emails
10. flag_urgent - Flag as urgent
11. no_action - No automated action needed

Decide the best action(s) and respond with JSON:
{{
    "primary_action": "<action_type>",
    "secondary_actions": ["<action_type>", ...],
    "action_params": {{
        // For auto_reply/draft_reply: {{"reply_intent": "acknowledge|answer|decline|forward"}}
        // For schedule_meeting: {{"suggested_time": "...", "duration_minutes": 60, "attendees": [...]}}
        // For create_task: {{"title": "...", "due_date": "..."}}
        // For label: {{"labels": ["Work", "Important"]}}
    }},
    "confidence": <0.0-1.0>,
    "reasoning": "<brief explanation>",
    "requires_approval": <true/false>,
    "risk_level": "<low/medium/high>"
}}

Be conservative - if uncertain, prefer draft_reply over auto_reply, and set requires_approval to true."""


class DecisionEngine:
    """
    Makes intelligent decisions about how to handle emails.
    """
    
    def __init__(self):
        if settings.OPENAI_API_KEY:
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        else:
            self.client = None
        self.model = "gpt-4o-mini"
    
    async def decide(
        self,
        email_data: Dict[str, Any],
        classification: Dict[str, Any],
        user_settings: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Decide what action(s) to take for an email.
        
        Args:
            email_data: Email information (subject, body, from, etc.)
            classification: Classification result (category, intent, entities, etc.)
            user_settings: User preferences for automation
            
        Returns:
            Decision with action type, params, confidence, and reasoning
        """
        logger.info(
            "Making decision",
            email_id=email_data.get('id'),
            category=classification.get('category')
        )
        
        # Try LLM-based decision first
        if self.client:
            try:
                return await self._decide_with_llm(email_data, classification, user_settings)
            except Exception as e:
                logger.warning(f"LLM decision failed: {e}, falling back to rules")
        
        # Fallback to rule-based decision
        return self._decide_with_rules(email_data, classification, user_settings)
    
    async def _decide_with_llm(
        self,
        email_data: Dict[str, Any],
        classification: Dict[str, Any],
        user_settings: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Make decision using LLM."""
        # Extract entities for prompt
        entities = classification.get('extracted_entities', {})
        
        prompt = DECISION_PROMPT.format(
            from_email=email_data.get('from_email', 'unknown'),
            from_name=email_data.get('from_name', ''),
            subject=email_data.get('subject', 'No subject'),
            category=classification.get('category', 'informational'),
            confidence=classification.get('confidence', 0.5),
            urgency_score=classification.get('urgency_score', 0.5),
            primary_intent=classification.get('primary_intent', 'unknown'),
            sentiment=classification.get('sentiment', 'neutral'),
            action_items=json.dumps(classification.get('extracted_actions', [])),
            people=', '.join(entities.get('people', [])[:5]) or 'None',
            dates=', '.join(entities.get('dates', [])[:3]) or 'None',
            auto_reply_enabled=user_settings.get('auto_reply_enabled', False),
            auto_label_enabled=user_settings.get('auto_label_enabled', True),
            auto_archive_spam=user_settings.get('auto_archive_spam', False)
        )
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are an intelligent email agent. Make careful decisions about how to handle emails. Always respond with valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=500
        )
        
        content = response.choices[0].message.content.strip()
        
        # Parse JSON response
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        
        result = json.loads(content)
        
        return {
            'primary_action': result.get('primary_action', 'no_action'),
            'secondary_actions': result.get('secondary_actions', []),
            'action_params': result.get('action_params', {}),
            'confidence': min(max(result.get('confidence', 0.5), 0.0), 1.0),
            'reasoning': result.get('reasoning', ''),
            'requires_approval': result.get('requires_approval', True),
            'risk_level': result.get('risk_level', 'medium')
        }
    
    def _decide_with_rules(
        self,
        email_data: Dict[str, Any],
        classification: Dict[str, Any],
        user_settings: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Make decision using rules (fallback)."""
        category = classification.get('category', 'informational')
        urgency = classification.get('urgency_score', 0.5)
        intent = classification.get('primary_intent', '')
        actions = classification.get('extracted_actions', [])
        
        primary_action = 'no_action'
        secondary_actions = []
        action_params = {}
        confidence = 0.6
        reasoning = ""
        requires_approval = True
        risk_level = 'low'
        
        # Spam handling
        if category == 'spam':
            if user_settings.get('auto_archive_spam', False):
                primary_action = 'delete'
                confidence = 0.9
                reasoning = "Detected as spam, auto-deleting per user settings"
                requires_approval = False
            else:
                primary_action = 'label'
                action_params = {'labels': ['Spam']}
                reasoning = "Detected as spam"
        
        # Urgent emails
        elif category == 'urgent' or urgency > 0.8:
            primary_action = 'flag_urgent'
            secondary_actions = ['star']
            confidence = 0.8
            reasoning = "High urgency email flagged for attention"
            requires_approval = False
            risk_level = 'low'
        
        # Meeting requests
        elif category == 'meeting' or intent == 'request_meeting':
            primary_action = 'draft_reply'
            action_params = {'reply_intent': 'acknowledge'}
            secondary_actions = ['schedule_meeting']
            reasoning = "Meeting request detected, drafting response and preparing calendar"
            requires_approval = True
            risk_level = 'medium'
        
        # Task assignments
        elif category == 'task' or intent == 'request_action':
            if actions:
                primary_action = 'create_task'
                action_params = {
                    'title': actions[0].get('action', 'New task'),
                    'due_date': actions[0].get('deadline')
                }
                secondary_actions = ['draft_reply']
                reasoning = "Task detected, creating task and drafting acknowledgment"
            else:
                primary_action = 'draft_reply'
                action_params = {'reply_intent': 'acknowledge'}
                reasoning = "Action requested, drafting acknowledgment"
            requires_approval = True
        
        # Support tickets
        elif category == 'ticket':
            primary_action = 'draft_reply'
            action_params = {'reply_intent': 'acknowledge'}
            secondary_actions = ['label']
            action_params['labels'] = ['Support']
            reasoning = "Support ticket detected, drafting response"
        
        # Informational emails
        elif category == 'informational':
            if user_settings.get('auto_label_enabled', True):
                primary_action = 'label'
                action_params = {'labels': ['Newsletters']}
                secondary_actions = ['mark_read']
                reasoning = "Informational email, labeling and marking read"
                requires_approval = False
            else:
                primary_action = 'no_action'
                reasoning = "Informational email, no action needed"
        
        # Promotional emails
        elif category == 'promotional':
            primary_action = 'label'
            action_params = {'labels': ['Promotions']}
            secondary_actions = ['archive'] if user_settings.get('auto_label_enabled') else []
            reasoning = "Promotional email detected"
            requires_approval = False
        
        # Default
        else:
            primary_action = 'no_action'
            reasoning = "No specific action determined for this email"
        
        return {
            'primary_action': primary_action,
            'secondary_actions': secondary_actions,
            'action_params': action_params,
            'confidence': confidence,
            'reasoning': reasoning,
            'requires_approval': requires_approval,
            'risk_level': risk_level
        }
    
    def should_auto_execute(
        self,
        decision: Dict[str, Any],
        user_settings: Dict[str, Any]
    ) -> bool:
        """
        Determine if an action should be auto-executed without approval.
        
        Args:
            decision: Decision from decide()
            user_settings: User automation settings
            
        Returns:
            True if should auto-execute
        """
        # Never auto-execute if requires approval
        if decision.get('requires_approval', True):
            return False
        
        # High risk actions always need approval
        if decision.get('risk_level') == 'high':
            return False
        
        # Low confidence needs approval
        if decision.get('confidence', 0) < 0.7:
            return False
        
        # Check action-specific rules
        action = decision.get('primary_action')
        
        # Never auto-send replies without user consent
        if action == 'auto_reply' and not user_settings.get('auto_reply_enabled', False):
            return False
        
        # Safe actions that can be auto-executed
        safe_actions = {'label', 'mark_read', 'archive', 'star', 'flag_urgent'}
        
        if action in safe_actions:
            return True
        
        # Delete only if spam and user has enabled
        if action == 'delete':
            return user_settings.get('auto_archive_spam', False)
        
        return False


# Singleton
_decision_engine = None


def get_decision_engine() -> DecisionEngine:
    """Get or create decision engine instance."""
    global _decision_engine
    if _decision_engine is None:
        _decision_engine = DecisionEngine()
    return _decision_engine

