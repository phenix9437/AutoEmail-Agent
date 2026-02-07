"""
Rules Engine - Evaluates user-defined automation rules against emails.
"""
import re
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import structlog

from app.models.automation_rule import AutomationRule
from app.models.email import Email
from app.models.classification import Classification

logger = structlog.get_logger()


class RulesEngine:
    """
    Evaluates automation rules against emails.
    """
    
    def __init__(self):
        self.operators = {
            'equals': self._op_equals,
            'not_equals': self._op_not_equals,
            'contains': self._op_contains,
            'not_contains': self._op_not_contains,
            'starts_with': self._op_starts_with,
            'ends_with': self._op_ends_with,
            'in': self._op_in,
            'not_in': self._op_not_in,
            'gt': self._op_gt,
            'gte': self._op_gte,
            'lt': self._op_lt,
            'lte': self._op_lte,
            'exists': self._op_exists,
            'not_exists': self._op_not_exists,
        }
    
    def evaluate_rules(
        self,
        email: Email,
        classification: Optional[Classification],
        rules: List[AutomationRule]
    ) -> List[Tuple[AutomationRule, float]]:
        """
        Evaluate all rules against an email.
        
        Args:
            email: Email to evaluate
            classification: Email classification (optional)
            rules: List of automation rules to check
            
        Returns:
            List of (matching_rule, match_score) tuples, sorted by priority
        """
        matches = []
        
        # Sort rules by priority (higher first)
        sorted_rules = sorted(rules, key=lambda r: r.priority, reverse=True)
        
        for rule in sorted_rules:
            if not rule.is_enabled:
                continue
            
            # Check rate limit
            if not self._check_rate_limit(rule):
                continue
            
            match_result = self.evaluate_rule(email, classification, rule)
            
            if match_result['matches']:
                matches.append((rule, match_result['score']))
                
                # Stop processing if rule says so
                if rule.stop_processing:
                    break
        
        return matches
    
    def evaluate_rule(
        self,
        email: Email,
        classification: Optional[Classification],
        rule: AutomationRule
    ) -> Dict[str, Any]:
        """
        Evaluate a single rule against an email.
        
        Args:
            email: Email to evaluate
            classification: Email classification
            rule: Rule to evaluate
            
        Returns:
            Match result with matched/unmatched conditions
        """
        # Build context for condition evaluation
        context = self._build_context(email, classification)
        
        # Evaluate main conditions (AND logic)
        main_conditions = rule.conditions or []
        matched_main = []
        unmatched_main = []
        
        for condition in main_conditions:
            if self._evaluate_condition(condition, context):
                matched_main.append(condition)
            else:
                unmatched_main.append(condition)
        
        main_matches = len(unmatched_main) == 0 and len(matched_main) > 0
        
        # Evaluate OR conditions
        or_conditions = rule.or_conditions or []
        or_matches = False
        matched_or = []
        
        if or_conditions:
            for condition in or_conditions:
                if self._evaluate_condition(condition, context):
                    matched_or.append(condition)
                    or_matches = True
        
        # Final match: main conditions AND (no OR conditions OR some OR conditions match)
        final_match = main_matches and (not or_conditions or or_matches)
        
        # Calculate match score
        total_conditions = len(main_conditions) + len(or_conditions)
        matched_conditions = len(matched_main) + len(matched_or)
        score = matched_conditions / total_conditions if total_conditions > 0 else 0
        
        return {
            'matches': final_match,
            'score': score,
            'matched_conditions': matched_main + matched_or,
            'unmatched_conditions': unmatched_main
        }
    
    def _build_context(
        self,
        email: Email,
        classification: Optional[Classification]
    ) -> Dict[str, Any]:
        """Build context dictionary for condition evaluation."""
        context = {
            'sender_email': email.from_email or '',
            'sender_domain': email.from_email.split('@')[1] if '@' in (email.from_email or '') else '',
            'sender_name': email.from_name or '',
            'subject': email.subject or '',
            'body': email.body_text or '',
            'snippet': email.snippet or '',
            'has_attachment': email.has_attachments,
            'is_unread': email.is_unread,
            'is_starred': email.is_starred,
            'labels': email.labels or [],
            'received_at': email.received_at,
        }
        
        if classification:
            context.update({
                'category': classification.category,
                'confidence': classification.confidence,
                'urgency': classification.urgency_score,
                'priority': classification.priority_score,
                'intent': classification.primary_intent,
                'sentiment': classification.sentiment,
            })
        
        return context
    
    def _evaluate_condition(
        self,
        condition: Dict[str, Any],
        context: Dict[str, Any]
    ) -> bool:
        """Evaluate a single condition against context."""
        condition_type = condition.get('type')
        operator = condition.get('operator')
        value = condition.get('value')
        
        # Map condition type to context field
        type_to_field = {
            'sender_email': 'sender_email',
            'sender_domain': 'sender_domain',
            'subject_contains': 'subject',
            'body_contains': 'body',
            'has_attachment': 'has_attachment',
            'category': 'category',
            'urgency_above': 'urgency',
            'urgency_below': 'urgency',
            'label_is': 'labels',
            'is_unread': 'is_unread',
            'intent': 'intent',
            'sentiment': 'sentiment',
        }
        
        field = type_to_field.get(condition_type, condition_type)
        actual_value = context.get(field)
        
        # Get operator function
        op_func = self.operators.get(operator)
        if not op_func:
            logger.warning(f"Unknown operator: {operator}")
            return False
        
        try:
            return op_func(actual_value, value)
        except Exception as e:
            logger.warning(f"Condition evaluation failed: {e}")
            return False
    
    # Operator implementations
    def _op_equals(self, actual, expected) -> bool:
        if isinstance(actual, str):
            return actual.lower() == str(expected).lower()
        return actual == expected
    
    def _op_not_equals(self, actual, expected) -> bool:
        return not self._op_equals(actual, expected)
    
    def _op_contains(self, actual, expected) -> bool:
        if isinstance(actual, str):
            return str(expected).lower() in actual.lower()
        if isinstance(actual, list):
            return expected in actual
        return False
    
    def _op_not_contains(self, actual, expected) -> bool:
        return not self._op_contains(actual, expected)
    
    def _op_starts_with(self, actual, expected) -> bool:
        if isinstance(actual, str):
            return actual.lower().startswith(str(expected).lower())
        return False
    
    def _op_ends_with(self, actual, expected) -> bool:
        if isinstance(actual, str):
            return actual.lower().endswith(str(expected).lower())
        return False
    
    def _op_in(self, actual, expected) -> bool:
        if isinstance(expected, list):
            if isinstance(actual, str):
                return actual.lower() in [str(e).lower() for e in expected]
            return actual in expected
        return False
    
    def _op_not_in(self, actual, expected) -> bool:
        return not self._op_in(actual, expected)
    
    def _op_gt(self, actual, expected) -> bool:
        try:
            return float(actual) > float(expected)
        except:
            return False
    
    def _op_gte(self, actual, expected) -> bool:
        try:
            return float(actual) >= float(expected)
        except:
            return False
    
    def _op_lt(self, actual, expected) -> bool:
        try:
            return float(actual) < float(expected)
        except:
            return False
    
    def _op_lte(self, actual, expected) -> bool:
        try:
            return float(actual) <= float(expected)
        except:
            return False
    
    def _op_exists(self, actual, expected) -> bool:
        return actual is not None and actual != '' and actual != []
    
    def _op_not_exists(self, actual, expected) -> bool:
        return not self._op_exists(actual, expected)
    
    def _check_rate_limit(self, rule: AutomationRule) -> bool:
        """Check if rule has exceeded rate limit."""
        if not rule.max_executions_per_day:
            return True
        
        today = datetime.utcnow().date()
        
        # Reset counter if it's a new day
        if rule.last_execution_date and rule.last_execution_date.date() < today:
            rule.executions_today = 0
        
        return rule.executions_today < rule.max_executions_per_day
    
    def get_actions_for_rules(
        self,
        matched_rules: List[Tuple[AutomationRule, float]]
    ) -> List[Dict[str, Any]]:
        """
        Get all actions from matched rules.
        
        Args:
            matched_rules: List of (rule, score) tuples
            
        Returns:
            List of action configurations
        """
        actions = []
        
        for rule, score in matched_rules:
            for action in rule.actions:
                actions.append({
                    'type': action.get('type'),
                    'params': action.get('params', {}),
                    'rule_id': rule.id,
                    'rule_name': rule.name,
                    'match_score': score,
                    'requires_approval': rule.require_approval
                })
        
        return actions


# Singleton
_rules_engine = None


def get_rules_engine() -> RulesEngine:
    """Get or create rules engine instance."""
    global _rules_engine
    if _rules_engine is None:
        _rules_engine = RulesEngine()
    return _rules_engine

