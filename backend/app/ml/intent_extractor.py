"""
Intent Extraction Pipeline.
Extracts primary intent, action items, and urgency from emails.
"""
import json
from typing import Dict, Any, List, Optional
import structlog
from openai import AsyncOpenAI
import re

from app.core.config import settings
from app.utils.exceptions import MLPipelineError

logger = structlog.get_logger()


# Common email intents
INTENTS = {
    "request_meeting": "Requesting to schedule a meeting or call",
    "request_information": "Asking for information or clarification",
    "request_action": "Asking someone to do something specific",
    "request_approval": "Seeking approval or permission",
    "request_feedback": "Asking for review or feedback",
    "provide_information": "Sharing information or updates",
    "provide_update": "Providing status update on something",
    "confirm_receipt": "Confirming receipt of something",
    "follow_up": "Following up on a previous conversation",
    "introduction": "Introducing oneself or others",
    "complaint": "Expressing dissatisfaction or reporting an issue",
    "thank_you": "Expressing gratitude",
    "invitation": "Inviting to an event or activity",
    "reminder": "Reminding about something",
    "notification": "Automated notification or alert",
    "promotion": "Marketing or promotional content",
    "other": "Other intent not covered above"
}

INTENT_PROMPT = """Analyze the following email and extract the intent and action items.

Email:
From: {from_email}
Subject: {subject}
Body:
{body}

Provide your analysis as a JSON object with the following structure:
{{
    "primary_intent": "<one of: request_meeting, request_information, request_action, request_approval, request_feedback, provide_information, provide_update, confirm_receipt, follow_up, introduction, complaint, thank_you, invitation, reminder, notification, promotion, other>",
    "intent_confidence": <0.0-1.0>,
    "secondary_intents": ["<intent1>", "<intent2>"],
    "urgency_score": <0.0-1.0>,
    "urgency_reason": "<brief explanation of urgency level>",
    "action_items": [
        {{
            "action": "<description of action needed>",
            "assignee": "<who should do it: 'me', 'sender', or specific person>",
            "deadline": "<extracted deadline or null>",
            "priority": "<high/medium/low>"
        }}
    ],
    "key_phrases": ["<important phrase 1>", "<important phrase 2>"],
    "sentiment": "<positive/negative/neutral>",
    "sentiment_score": <-1.0 to 1.0>
}}

Only respond with the JSON object."""


class IntentExtractor:
    """
    Intent and action item extractor using LLM.
    """
    
    def __init__(self):
        if not settings.OPENAI_API_KEY:
            logger.warning("OpenAI API key not configured, using fallback intent extraction")
            self.client = None
        else:
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        
        self.model = "gpt-4o-mini"
        self.intents = list(INTENTS.keys())
    
    async def extract(
        self,
        subject: str,
        body: str,
        from_email: str
    ) -> Dict[str, Any]:
        """
        Extract intent and action items from an email.
        
        Args:
            subject: Email subject
            body: Email body text
            from_email: Sender email
            
        Returns:
            Intent extraction result
        """
        # Truncate body if too long
        max_body_length = 3000
        if body and len(body) > max_body_length:
            body = body[:max_body_length] + "..."
        
        try:
            if self.client:
                return await self._extract_with_llm(subject, body or "", from_email)
            else:
                return self._extract_with_rules(subject, body or "")
                
        except Exception as e:
            logger.error("Intent extraction failed", error=str(e))
            return self._fallback_result()
    
    async def _extract_with_llm(
        self,
        subject: str,
        body: str,
        from_email: str
    ) -> Dict[str, Any]:
        """Extract intent using OpenAI LLM."""
        prompt = INTENT_PROMPT.format(
            from_email=from_email,
            subject=subject,
            body=body
        )
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are an expert at analyzing email intent and extracting action items. Always respond with valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2,
            max_tokens=800
        )
        
        content = response.choices[0].message.content.strip()
        
        try:
            # Clean up potential markdown code blocks
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            
            result = json.loads(content)
            
            # Validate and normalize
            if result.get('primary_intent') not in self.intents:
                result['primary_intent'] = 'other'
            
            return {
                'primary_intent': result.get('primary_intent', 'other'),
                'intent_confidence': min(max(result.get('intent_confidence', 0.5), 0.0), 1.0),
                'secondary_intents': result.get('secondary_intents', []),
                'urgency_score': min(max(result.get('urgency_score', 0.5), 0.0), 1.0),
                'urgency_reason': result.get('urgency_reason', ''),
                'action_items': result.get('action_items', []),
                'key_phrases': result.get('key_phrases', []),
                'sentiment': result.get('sentiment', 'neutral'),
                'sentiment_score': min(max(result.get('sentiment_score', 0.0), -1.0), 1.0)
            }
            
        except json.JSONDecodeError:
            logger.warning("Failed to parse intent extraction response")
            return self._extract_with_rules(subject, body)
    
    def _extract_with_rules(self, subject: str, body: str) -> Dict[str, Any]:
        """Fallback rule-based intent extraction."""
        subject_lower = (subject or "").lower()
        body_lower = (body or "").lower()
        combined = f"{subject_lower} {body_lower}"
        
        # Detect primary intent
        intent_scores = {intent: 0.0 for intent in self.intents}
        
        # Meeting indicators
        if any(w in combined for w in ['meeting', 'schedule', 'call', 'zoom', 'calendar', 'invite']):
            intent_scores['request_meeting'] += 0.5
        
        # Information request
        if any(w in combined for w in ['?', 'what', 'how', 'when', 'where', 'why', 'can you tell', 'could you explain']):
            intent_scores['request_information'] += 0.4
        
        # Action request
        if any(w in combined for w in ['please', 'can you', 'could you', 'would you', 'need you to', 'kindly']):
            intent_scores['request_action'] += 0.4
        
        # Approval request
        if any(w in combined for w in ['approve', 'approval', 'authorize', 'permission', 'sign off']):
            intent_scores['request_approval'] += 0.5
        
        # Feedback request
        if any(w in combined for w in ['feedback', 'review', 'thoughts', 'opinion', 'comments']):
            intent_scores['request_feedback'] += 0.4
        
        # Follow up
        if any(w in combined for w in ['follow up', 'following up', 'checking in', 'status update', 'any update']):
            intent_scores['follow_up'] += 0.5
        
        # Complaint
        if any(w in combined for w in ['issue', 'problem', 'not working', 'bug', 'error', 'complaint', 'disappointed']):
            intent_scores['complaint'] += 0.4
        
        # Thank you
        if any(w in combined for w in ['thank you', 'thanks', 'grateful', 'appreciate']):
            intent_scores['thank_you'] += 0.3
        
        # Determine primary intent
        primary_intent = max(intent_scores, key=intent_scores.get)
        if intent_scores[primary_intent] == 0:
            primary_intent = 'provide_information'
        
        # Urgency detection
        urgency_score = 0.5
        urgency_reason = ""
        
        urgent_words = ['urgent', 'asap', 'immediately', 'emergency', 'critical', 'deadline']
        if any(w in combined for w in urgent_words):
            urgency_score = 0.9
            urgency_reason = "Contains urgent keywords"
        elif '!' in subject:
            urgency_score = 0.7
            urgency_reason = "Subject contains exclamation mark"
        
        # Sentiment detection
        sentiment = 'neutral'
        sentiment_score = 0.0
        
        positive_words = ['thank', 'great', 'excellent', 'happy', 'pleased', 'appreciate']
        negative_words = ['issue', 'problem', 'disappointed', 'frustrated', 'concern', 'complaint']
        
        pos_count = sum(1 for w in positive_words if w in combined)
        neg_count = sum(1 for w in negative_words if w in combined)
        
        if pos_count > neg_count:
            sentiment = 'positive'
            sentiment_score = min(pos_count * 0.2, 1.0)
        elif neg_count > pos_count:
            sentiment = 'negative'
            sentiment_score = -min(neg_count * 0.2, 1.0)
        
        # Extract action items (simple heuristic)
        action_items = []
        action_patterns = [
            r'please\s+(\w+\s+[\w\s]+?)(?:\.|$)',
            r'can you\s+(\w+\s+[\w\s]+?)(?:\?|$)',
            r'need you to\s+(\w+\s+[\w\s]+?)(?:\.|$)',
        ]
        
        for pattern in action_patterns:
            matches = re.findall(pattern, combined, re.IGNORECASE)
            for match in matches[:3]:  # Limit to 3 actions
                action_items.append({
                    'action': match.strip()[:100],
                    'assignee': 'me',
                    'deadline': None,
                    'priority': 'medium'
                })
        
        return {
            'primary_intent': primary_intent,
            'intent_confidence': min(intent_scores[primary_intent] + 0.3, 0.9),
            'secondary_intents': [k for k, v in sorted(intent_scores.items(), key=lambda x: -x[1])[:2] if v > 0],
            'urgency_score': urgency_score,
            'urgency_reason': urgency_reason,
            'action_items': action_items,
            'key_phrases': [],
            'sentiment': sentiment,
            'sentiment_score': sentiment_score
        }
    
    def _fallback_result(self) -> Dict[str, Any]:
        """Return fallback result when extraction fails."""
        return {
            'primary_intent': 'other',
            'intent_confidence': 0.3,
            'secondary_intents': [],
            'urgency_score': 0.5,
            'urgency_reason': 'Unable to determine',
            'action_items': [],
            'key_phrases': [],
            'sentiment': 'neutral',
            'sentiment_score': 0.0
        }
    
    def compute_priority_score(
        self,
        urgency_score: float,
        category: str,
        has_action_items: bool,
        is_from_important_sender: bool = False
    ) -> float:
        """
        Compute overall priority score for an email.
        
        Args:
            urgency_score: Urgency score from intent extraction
            category: Email category from classification
            has_action_items: Whether email has action items
            is_from_important_sender: Whether sender is marked important
            
        Returns:
            Priority score 0.0-1.0
        """
        score = urgency_score * 0.4
        
        # Category weights
        category_weights = {
            'urgent': 0.3,
            'task': 0.2,
            'meeting': 0.15,
            'ticket': 0.15,
            'informational': 0.05,
            'personal': 0.05,
            'promotional': 0.0,
            'spam': 0.0
        }
        
        score += category_weights.get(category, 0.1)
        
        if has_action_items:
            score += 0.15
        
        if is_from_important_sender:
            score += 0.15
        
        return min(score, 1.0)

