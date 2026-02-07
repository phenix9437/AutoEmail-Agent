"""
Confidence Scorer - Calculates confidence scores for agent decisions.
"""
from typing import Dict, Any, List
import structlog

logger = structlog.get_logger()


class ConfidenceScorer:
    """
    Calculates confidence scores for agent decisions.
    Combines multiple signals to determine overall confidence.
    """
    
    def __init__(self):
        # Weights for different confidence components
        self.weights = {
            'classification': 0.25,
            'intent': 0.20,
            'action_match': 0.25,
            'historical': 0.15,
            'rule_match': 0.15
        }
    
    def calculate_confidence(
        self,
        classification_confidence: float,
        intent_confidence: float,
        action_confidence: float,
        historical_success_rate: float = 0.7,
        rule_match_score: float = 0.0
    ) -> Dict[str, Any]:
        """
        Calculate overall confidence score.
        
        Args:
            classification_confidence: Confidence from email classifier
            intent_confidence: Confidence from intent extractor
            action_confidence: Confidence from decision engine
            historical_success_rate: Success rate of similar past actions
            rule_match_score: How well email matches automation rules
            
        Returns:
            Confidence breakdown and overall score
        """
        # Normalize all scores to 0-1
        scores = {
            'classification': min(max(classification_confidence, 0.0), 1.0),
            'intent': min(max(intent_confidence, 0.0), 1.0),
            'action_match': min(max(action_confidence, 0.0), 1.0),
            'historical': min(max(historical_success_rate, 0.0), 1.0),
            'rule_match': min(max(rule_match_score, 0.0), 1.0)
        }
        
        # Calculate weighted average
        overall = sum(
            scores[key] * self.weights[key]
            for key in scores
        )
        
        # Determine confidence level
        if overall >= 0.8:
            level = 'high'
        elif overall >= 0.6:
            level = 'medium'
        else:
            level = 'low'
        
        return {
            'overall_confidence': overall,
            'confidence_level': level,
            'breakdown': scores,
            'weights': self.weights
        }
    
    def assess_risk(
        self,
        action_type: str,
        confidence: Dict[str, Any],
        email_category: str,
        is_from_known_sender: bool = False
    ) -> Dict[str, Any]:
        """
        Assess risk level for an action.
        
        Args:
            action_type: Type of action being considered
            confidence: Confidence scores from calculate_confidence
            email_category: Classified email category
            is_from_known_sender: Whether sender is known/trusted
            
        Returns:
            Risk assessment
        """
        # Base risk by action type
        action_risk = {
            'auto_reply': 0.7,      # High risk - sends email
            'draft_reply': 0.3,     # Low risk - just creates draft
            'schedule_meeting': 0.6, # Medium-high risk
            'create_task': 0.2,     # Low risk
            'label': 0.1,           # Very low risk
            'archive': 0.2,         # Low risk
            'delete': 0.5,          # Medium risk
            'mark_read': 0.1,       # Very low risk
            'mark_unread': 0.1,     # Very low risk
            'star': 0.1,            # Very low risk
            'unstar': 0.1,          # Very low risk
            'flag_urgent': 0.1,     # Very low risk
            'no_action': 0.0        # No risk
        }
        
        base_risk = action_risk.get(action_type, 0.5)
        
        # Adjust for confidence
        overall_confidence = confidence.get('overall_confidence', 0.5)
        confidence_adjustment = (1 - overall_confidence) * 0.3
        
        # Adjust for category
        category_risk_modifier = {
            'spam': -0.2,           # Lower risk for spam actions
            'urgent': 0.1,          # Slightly higher risk for urgent
            'meeting': 0.1,
            'task': 0.0,
            'ticket': 0.1,
            'informational': -0.1,
            'personal': 0.2,        # Higher risk for personal
            'promotional': -0.1
        }
        
        category_adjustment = category_risk_modifier.get(email_category, 0.0)
        
        # Adjust for known sender
        sender_adjustment = -0.1 if is_from_known_sender else 0.0
        
        # Calculate final risk
        final_risk = min(max(
            base_risk + confidence_adjustment + category_adjustment + sender_adjustment,
            0.0
        ), 1.0)
        
        # Determine risk level
        if final_risk >= 0.7:
            risk_level = 'high'
        elif final_risk >= 0.4:
            risk_level = 'medium'
        else:
            risk_level = 'low'
        
        return {
            'risk_score': final_risk,
            'risk_level': risk_level,
            'requires_approval': risk_level in ['high', 'medium'] or overall_confidence < 0.7,
            'factors': {
                'base_action_risk': base_risk,
                'confidence_adjustment': confidence_adjustment,
                'category_adjustment': category_adjustment,
                'sender_adjustment': sender_adjustment
            }
        }
    
    def get_recommendation(
        self,
        confidence: Dict[str, Any],
        risk: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Get recommendation based on confidence and risk assessment.
        
        Args:
            confidence: Confidence scores
            risk: Risk assessment
            
        Returns:
            Recommendation with reasoning
        """
        overall_confidence = confidence.get('overall_confidence', 0.5)
        risk_level = risk.get('risk_level', 'medium')
        
        if overall_confidence >= 0.8 and risk_level == 'low':
            recommendation = 'auto_execute'
            reasoning = "High confidence and low risk - safe to auto-execute"
        elif overall_confidence >= 0.6 and risk_level != 'high':
            recommendation = 'suggest_with_approval'
            reasoning = "Moderate confidence - suggest action but require approval"
        elif risk_level == 'high':
            recommendation = 'manual_review'
            reasoning = "High risk action - requires manual review"
        else:
            recommendation = 'suggest_only'
            reasoning = "Low confidence - suggest action but don't recommend execution"
        
        return {
            'recommendation': recommendation,
            'reasoning': reasoning,
            'confidence_level': confidence.get('confidence_level'),
            'risk_level': risk_level
        }


# Singleton
_scorer = None


def get_confidence_scorer() -> ConfidenceScorer:
    """Get or create confidence scorer instance."""
    global _scorer
    if _scorer is None:
        _scorer = ConfidenceScorer()
    return _scorer

