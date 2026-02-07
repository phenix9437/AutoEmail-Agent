"""
Email Classification Pipeline using LLM.
Classifies emails into categories: spam, urgent, meeting, task, ticket, informational, personal, promotional.
"""
import json
from typing import Dict, Any, List, Optional, Tuple
import structlog
from openai import AsyncOpenAI
import time

from app.core.config import settings
from app.utils.exceptions import MLPipelineError

logger = structlog.get_logger()

# Classification categories with descriptions
CATEGORIES = {
    "spam": "Unsolicited, unwanted, or potentially malicious emails including phishing attempts",
    "urgent": "Time-sensitive emails requiring immediate attention or action",
    "meeting": "Meeting requests, calendar invites, scheduling discussions, or meeting-related follow-ups",
    "task": "Emails assigning tasks, requesting work to be done, or containing action items",
    "ticket": "Support tickets, bug reports, customer service requests, or issue tracking",
    "informational": "Newsletters, updates, announcements, or general information sharing",
    "personal": "Personal correspondence, social communications, or non-work related emails",
    "promotional": "Marketing emails, sales offers, promotions, or advertising content"
}

CLASSIFICATION_PROMPT = """You are an expert email classifier. Analyze the following email and classify it into exactly ONE of these categories:

Categories:
- spam: Unsolicited, unwanted, or potentially malicious emails including phishing attempts
- urgent: Time-sensitive emails requiring immediate attention or action
- meeting: Meeting requests, calendar invites, scheduling discussions
- task: Emails assigning tasks, requesting work to be done, or containing action items
- ticket: Support tickets, bug reports, customer service requests
- informational: Newsletters, updates, announcements, or general information
- personal: Personal correspondence, social communications
- promotional: Marketing emails, sales offers, promotions

Email Details:
From: {from_email} ({from_name})
Subject: {subject}
Body:
{body}

Respond with a JSON object containing:
{{
    "category": "<primary category>",
    "confidence": <0.0-1.0>,
    "category_scores": {{"spam": <score>, "urgent": <score>, "meeting": <score>, "task": <score>, "ticket": <score>, "informational": <score>, "personal": <score>, "promotional": <score>}},
    "reasoning": "<brief explanation for the classification>"
}}

Only respond with the JSON object, no additional text."""


class EmailClassifier:
    """
    Email classifier using OpenAI GPT for accurate categorization.
    """
    
    def __init__(self):
        if not settings.OPENAI_API_KEY:
            logger.warning("OpenAI API key not configured, using fallback classifier")
            self.client = None
        else:
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        
        self.model = "gpt-4o-mini"  # Cost-effective for classification
        self.categories = list(CATEGORIES.keys())
    
    async def classify(
        self,
        subject: str,
        body: str,
        from_email: str,
        from_name: str = ""
    ) -> Dict[str, Any]:
        """
        Classify an email into a category.
        
        Args:
            subject: Email subject
            body: Email body text
            from_email: Sender email address
            from_name: Sender name
            
        Returns:
            Classification result with category, confidence, and scores
        """
        start_time = time.time()
        
        # Truncate body if too long
        max_body_length = 3000
        if body and len(body) > max_body_length:
            body = body[:max_body_length] + "..."
        
        try:
            if self.client:
                result = await self._classify_with_llm(
                    subject=subject,
                    body=body or "",
                    from_email=from_email,
                    from_name=from_name or ""
                )
            else:
                result = self._classify_with_rules(
                    subject=subject,
                    body=body or "",
                    from_email=from_email
                )
            
            processing_time = int((time.time() - start_time) * 1000)
            result['processing_time_ms'] = processing_time
            result['model_version'] = self.model if self.client else 'rule-based-v1'
            
            logger.info(
                "Email classified",
                category=result['category'],
                confidence=result['confidence'],
                processing_time_ms=processing_time
            )
            
            return result
            
        except Exception as e:
            logger.error("Classification failed", error=str(e))
            # Return fallback classification
            return {
                'category': 'informational',
                'confidence': 0.3,
                'category_scores': {cat: 0.125 for cat in self.categories},
                'reasoning': f"Classification failed: {str(e)}",
                'processing_time_ms': int((time.time() - start_time) * 1000),
                'model_version': 'fallback'
            }
    
    async def _classify_with_llm(
        self,
        subject: str,
        body: str,
        from_email: str,
        from_name: str
    ) -> Dict[str, Any]:
        """Classify using OpenAI LLM."""
        prompt = CLASSIFICATION_PROMPT.format(
            from_email=from_email,
            from_name=from_name,
            subject=subject,
            body=body
        )
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are an expert email classification assistant. Always respond with valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,  # Low temperature for consistent classification
            max_tokens=500
        )
        
        content = response.choices[0].message.content.strip()
        
        # Parse JSON response
        try:
            # Clean up potential markdown code blocks
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            
            result = json.loads(content)
            
            # Validate category
            if result.get('category') not in self.categories:
                result['category'] = 'informational'
            
            # Ensure all required fields
            return {
                'category': result.get('category', 'informational'),
                'confidence': min(max(result.get('confidence', 0.5), 0.0), 1.0),
                'category_scores': result.get('category_scores', {}),
                'reasoning': result.get('reasoning', '')
            }
            
        except json.JSONDecodeError:
            logger.warning("Failed to parse LLM response as JSON", content=content)
            # Try to extract category from text
            category = self._extract_category_from_text(content)
            return {
                'category': category,
                'confidence': 0.6,
                'category_scores': {cat: 0.1 for cat in self.categories},
                'reasoning': content
            }
    
    def _classify_with_rules(
        self,
        subject: str,
        body: str,
        from_email: str
    ) -> Dict[str, Any]:
        """Fallback rule-based classification."""
        subject_lower = (subject or "").lower()
        body_lower = (body or "").lower()
        from_lower = from_email.lower()
        
        scores = {cat: 0.0 for cat in self.categories}
        
        # Spam indicators
        spam_keywords = ['unsubscribe', 'click here', 'act now', 'limited time', 'winner', 'congratulations', 'nigerian prince']
        if any(kw in subject_lower or kw in body_lower for kw in spam_keywords):
            scores['spam'] += 0.5
        if 'noreply' in from_lower or 'no-reply' in from_lower:
            scores['promotional'] += 0.2
        
        # Urgent indicators
        urgent_keywords = ['urgent', 'asap', 'immediately', 'critical', 'emergency', 'deadline']
        if any(kw in subject_lower for kw in urgent_keywords):
            scores['urgent'] += 0.6
        if '!' in subject:
            scores['urgent'] += 0.1
        
        # Meeting indicators
        meeting_keywords = ['meeting', 'calendar', 'invite', 'schedule', 'call', 'zoom', 'teams', 'conference']
        if any(kw in subject_lower or kw in body_lower for kw in meeting_keywords):
            scores['meeting'] += 0.5
        
        # Task indicators
        task_keywords = ['please', 'can you', 'could you', 'need you to', 'task', 'action required', 'todo', 'to do']
        if any(kw in subject_lower or kw in body_lower for kw in task_keywords):
            scores['task'] += 0.4
        
        # Ticket indicators
        ticket_keywords = ['ticket', 'issue', 'bug', 'support', 'help', 'problem', 'error', 'fix']
        if any(kw in subject_lower or kw in body_lower for kw in ticket_keywords):
            scores['ticket'] += 0.5
        
        # Promotional indicators
        promo_keywords = ['sale', 'discount', 'offer', 'deal', 'promotion', 'off', '%', 'save']
        if any(kw in subject_lower or kw in body_lower for kw in promo_keywords):
            scores['promotional'] += 0.5
        
        # Informational gets base score
        scores['informational'] += 0.2
        
        # Normalize scores
        total = sum(scores.values())
        if total > 0:
            scores = {k: v/total for k, v in scores.items()}
        
        # Get top category
        category = max(scores, key=scores.get)
        confidence = scores[category]
        
        return {
            'category': category,
            'confidence': confidence,
            'category_scores': scores,
            'reasoning': 'Rule-based classification'
        }
    
    def _extract_category_from_text(self, text: str) -> str:
        """Try to extract category from text response."""
        text_lower = text.lower()
        for category in self.categories:
            if category in text_lower:
                return category
        return 'informational'
    
    async def classify_batch(
        self,
        emails: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Classify multiple emails.
        
        Args:
            emails: List of email dictionaries with subject, body, from_email, from_name
            
        Returns:
            List of classification results
        """
        results = []
        for email in emails:
            result = await self.classify(
                subject=email.get('subject', ''),
                body=email.get('body_text', ''),
                from_email=email.get('from_email', ''),
                from_name=email.get('from_name', '')
            )
            result['email_id'] = email.get('id')
            results.append(result)
        
        return results

