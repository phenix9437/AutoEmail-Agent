"""
Named Entity Recognition (NER) Engine.
Extracts entities like people, organizations, dates, times, locations, etc.
"""
import re
from typing import Dict, Any, List
from datetime import datetime
import structlog

try:
    import spacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False

from app.core.config import settings

logger = structlog.get_logger()


class NEREngine:
    """
    Named Entity Recognition engine for extracting entities from emails.
    Uses spaCy for NER with custom rules for email-specific entities.
    """
    
    def __init__(self):
        self.nlp = None
        if SPACY_AVAILABLE:
            try:
                self.nlp = spacy.load("en_core_web_sm")
                logger.info("spaCy model loaded successfully")
            except OSError:
                logger.warning("spaCy model not found, using regex-only NER")
        else:
            logger.warning("spaCy not available, using regex-only NER")
        
        # Compile regex patterns
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Compile regex patterns for entity extraction."""
        # Email pattern
        self.email_pattern = re.compile(
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        )
        
        # Phone patterns
        self.phone_patterns = [
            re.compile(r'\+?1?[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'),  # US format
            re.compile(r'\+\d{1,3}[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}'),  # International
        ]
        
        # URL pattern
        self.url_pattern = re.compile(
            r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+[/\w\-._~:/?#\[\]@!$&\'()*+,;=%]*'
        )
        
        # Date patterns
        self.date_patterns = [
            # MM/DD/YYYY or DD/MM/YYYY
            re.compile(r'\b\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}\b'),
            # Month DD, YYYY
            re.compile(r'\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2}(?:st|nd|rd|th)?,?\s*\d{4}\b', re.IGNORECASE),
            # Relative dates
            re.compile(r'\b(?:today|tomorrow|yesterday|next\s+(?:week|month|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|this\s+(?:week|month|monday|tuesday|wednesday|thursday|friday|saturday|sunday))\b', re.IGNORECASE),
            # Day of week
            re.compile(r'\b(?:on\s+)?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b', re.IGNORECASE),
        ]
        
        # Time patterns
        self.time_patterns = [
            re.compile(r'\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM|am|pm)?\b'),
            re.compile(r'\b\d{1,2}\s*(?:AM|PM|am|pm)\b'),
            re.compile(r'\b(?:noon|midnight|morning|afternoon|evening)\b', re.IGNORECASE),
        ]
        
        # Money patterns
        self.money_patterns = [
            re.compile(r'\$\d+(?:,\d{3})*(?:\.\d{2})?'),
            re.compile(r'(?:USD|EUR|GBP|JPY)\s*\d+(?:,\d{3})*(?:\.\d{2})?'),
            re.compile(r'\d+(?:,\d{3})*(?:\.\d{2})?\s*(?:dollars|euros|pounds)'),
        ]
    
    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """
        Extract all entities from text.
        
        Args:
            text: Input text to extract entities from
            
        Returns:
            Dictionary of entity types to lists of extracted entities
        """
        if not text:
            return self._empty_result()
        
        entities = {
            'people': [],
            'organizations': [],
            'dates': [],
            'times': [],
            'locations': [],
            'money': [],
            'emails': [],
            'phone_numbers': [],
            'urls': []
        }
        
        # spaCy NER for people, orgs, locations
        if self.nlp:
            entities.update(self._extract_with_spacy(text))
        
        # Regex-based extraction
        entities['emails'] = list(set(self.email_pattern.findall(text)))
        
        for pattern in self.phone_patterns:
            entities['phone_numbers'].extend(pattern.findall(text))
        entities['phone_numbers'] = list(set(entities['phone_numbers']))
        
        entities['urls'] = list(set(self.url_pattern.findall(text)))
        
        for pattern in self.date_patterns:
            entities['dates'].extend(pattern.findall(text))
        entities['dates'] = list(set(entities['dates']))
        
        for pattern in self.time_patterns:
            entities['times'].extend(pattern.findall(text))
        entities['times'] = list(set(entities['times']))
        
        for pattern in self.money_patterns:
            entities['money'].extend(pattern.findall(text))
        entities['money'] = list(set(entities['money']))
        
        logger.debug(
            "Entities extracted",
            people=len(entities['people']),
            dates=len(entities['dates']),
            emails=len(entities['emails'])
        )
        
        return entities
    
    def _extract_with_spacy(self, text: str) -> Dict[str, List[str]]:
        """Extract entities using spaCy NER."""
        result = {
            'people': [],
            'organizations': [],
            'locations': []
        }
        
        try:
            # Process text (limit length for performance)
            doc = self.nlp(text[:10000])
            
            for ent in doc.ents:
                if ent.label_ == 'PERSON':
                    result['people'].append(ent.text)
                elif ent.label_ == 'ORG':
                    result['organizations'].append(ent.text)
                elif ent.label_ in ['GPE', 'LOC', 'FAC']:
                    result['locations'].append(ent.text)
            
            # Deduplicate
            result = {k: list(set(v)) for k, v in result.items()}
            
        except Exception as e:
            logger.warning("spaCy extraction failed", error=str(e))
        
        return result
    
    def _empty_result(self) -> Dict[str, List[str]]:
        """Return empty entity result."""
        return {
            'people': [],
            'organizations': [],
            'dates': [],
            'times': [],
            'locations': [],
            'money': [],
            'emails': [],
            'phone_numbers': [],
            'urls': []
        }
    
    def extract_from_email(
        self,
        subject: str,
        body: str,
        from_email: str = None,
        to_emails: List[str] = None
    ) -> Dict[str, List[str]]:
        """
        Extract entities from email content.
        
        Args:
            subject: Email subject
            body: Email body
            from_email: Sender email
            to_emails: Recipient emails
            
        Returns:
            Extracted entities
        """
        # Combine subject and body
        full_text = f"{subject or ''}\n\n{body or ''}"
        
        entities = self.extract_entities(full_text)
        
        # Add explicit email addresses
        if from_email and from_email not in entities['emails']:
            entities['emails'].append(from_email)
        
        if to_emails:
            for email in to_emails:
                if email not in entities['emails']:
                    entities['emails'].append(email)
        
        return entities
    
    def get_key_entities(self, entities: Dict[str, List[str]]) -> Dict[str, Any]:
        """
        Get key/primary entities from extraction results.
        
        Args:
            entities: Full entity extraction result
            
        Returns:
            Key entities summary
        """
        return {
            'primary_person': entities['people'][0] if entities['people'] else None,
            'primary_org': entities['organizations'][0] if entities['organizations'] else None,
            'next_date': entities['dates'][0] if entities['dates'] else None,
            'next_time': entities['times'][0] if entities['times'] else None,
            'has_deadline': len(entities['dates']) > 0 or len(entities['times']) > 0,
            'has_people': len(entities['people']) > 0,
            'has_money': len(entities['money']) > 0
        }

