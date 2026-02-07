"""
Style Service - Writing style learning and reply generation.
"""
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
import structlog
from openai import AsyncOpenAI

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.models.user import User
from app.models.email import Email
from app.models.style_embedding import StyleEmbedding
from app.ml.embeddings import EmbeddingService
from app.utils.exceptions import MLPipelineError

logger = structlog.get_logger()


REPLY_GENERATION_PROMPT = """You are an AI assistant helping to draft email replies.

Original Email:
From: {from_email} ({from_name})
Subject: {subject}
Body:
{body}

User's Writing Style Profile:
{style_profile}

Instructions:
- Write a reply that matches the user's writing style
- Tone: {tone}
- The reply should be {length}
{custom_instructions}

Generate a professional email reply. Only output the reply body, no subject line or headers."""


class StyleService:
    """
    Service for learning user writing style and generating style-matched replies.
    """
    
    def __init__(self, user: User, db: AsyncSession):
        self.user = user
        self.db = db
        self.embedding_service = EmbeddingService()
        
        if settings.OPENAI_API_KEY:
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        else:
            self.client = None
    
    async def learn_style_from_sent_emails(
        self,
        sent_emails: List[Email],
        batch_size: int = 50
    ) -> Dict[str, Any]:
        """
        Learn user's writing style from their sent emails.
        
        Args:
            sent_emails: List of sent emails to learn from
            batch_size: Number of emails to process at once
            
        Returns:
            Style learning result
        """
        logger.info(
            "Learning style from sent emails",
            user_id=self.user.id,
            email_count=len(sent_emails)
        )
        
        processed = 0
        embeddings = []
        style_features = []
        
        for i in range(0, len(sent_emails), batch_size):
            batch = sent_emails[i:i + batch_size]
            
            for email in batch:
                try:
                    # Generate embedding
                    text = f"{email.subject or ''}\n\n{email.body_text or ''}"
                    embedding = await self.embedding_service.embed_text(text)
                    
                    # Extract style features
                    features = self._extract_style_features(email.body_text or "")
                    
                    # Save embedding
                    style_embedding = StyleEmbedding(
                        user_id=self.user.id,
                        source_email_id=email.gmail_message_id,
                        embedding=embedding,
                        embedding_model=self.embedding_service.model,
                        embedding_dimension=self.embedding_service.dimension,
                        style_features=features,
                        email_subject=email.subject,
                        email_length=len(email.body_text or ""),
                        email_type='sent',
                        email_sent_at=email.received_at
                    )
                    
                    self.db.add(style_embedding)
                    embeddings.append(embedding)
                    style_features.append(features)
                    processed += 1
                    
                except Exception as e:
                    logger.warning(f"Failed to process email {email.id}: {e}")
        
        await self.db.commit()
        
        # Compute aggregate style vector
        if embeddings:
            avg_embedding = self.embedding_service.average_embeddings(embeddings)
            self.user.style_vector = json.dumps(avg_embedding)
            self.user.style_last_updated = datetime.utcnow()
            await self.db.commit()
        
        # Aggregate style features
        aggregated_features = self._aggregate_style_features(style_features)
        
        return {
            'processed': processed,
            'total': len(sent_emails),
            'style_features': aggregated_features
        }
    
    def _extract_style_features(self, text: str) -> Dict[str, Any]:
        """Extract writing style features from text."""
        if not text:
            return {}
        
        words = text.split()
        sentences = [s.strip() for s in text.replace('!', '.').replace('?', '.').split('.') if s.strip()]
        
        # Basic metrics
        word_count = len(words)
        sentence_count = len(sentences) if sentences else 1
        avg_word_length = sum(len(w) for w in words) / word_count if words else 0
        avg_sentence_length = word_count / sentence_count
        
        # Punctuation analysis
        exclamations = text.count('!')
        questions = text.count('?')
        commas = text.count(',')
        
        # Common phrases
        common_greetings = ['hi', 'hello', 'hey', 'dear', 'good morning', 'good afternoon']
        common_closings = ['thanks', 'thank you', 'regards', 'best', 'cheers', 'sincerely']
        
        text_lower = text.lower()
        greeting_used = next((g for g in common_greetings if g in text_lower[:50]), None)
        closing_used = next((c for c in common_closings if c in text_lower[-100:]), None)
        
        # Formality indicators
        formal_words = ['please', 'kindly', 'would', 'could', 'appreciate', 'regarding']
        informal_words = ['hey', 'yeah', 'gonna', 'wanna', 'cool', 'awesome']
        
        formal_count = sum(1 for w in formal_words if w in text_lower)
        informal_count = sum(1 for w in informal_words if w in text_lower)
        
        formality_score = (formal_count - informal_count + 5) / 10  # Normalize to ~0-1
        formality_score = max(0, min(1, formality_score))
        
        return {
            'word_count': word_count,
            'sentence_count': sentence_count,
            'avg_word_length': round(avg_word_length, 2),
            'avg_sentence_length': round(avg_sentence_length, 2),
            'exclamation_count': exclamations,
            'question_count': questions,
            'formality_score': round(formality_score, 2),
            'greeting': greeting_used,
            'closing': closing_used
        }
    
    def _aggregate_style_features(self, features_list: List[Dict]) -> Dict[str, Any]:
        """Aggregate style features from multiple emails."""
        if not features_list:
            return {}
        
        # Compute averages
        avg_word_length = sum(f.get('avg_word_length', 0) for f in features_list) / len(features_list)
        avg_sentence_length = sum(f.get('avg_sentence_length', 0) for f in features_list) / len(features_list)
        avg_formality = sum(f.get('formality_score', 0.5) for f in features_list) / len(features_list)
        
        # Find most common patterns
        greetings = [f.get('greeting') for f in features_list if f.get('greeting')]
        closings = [f.get('closing') for f in features_list if f.get('closing')]
        
        common_greeting = max(set(greetings), key=greetings.count) if greetings else None
        common_closing = max(set(closings), key=closings.count) if closings else None
        
        # Determine tone
        if avg_formality > 0.7:
            tone = 'formal'
        elif avg_formality < 0.3:
            tone = 'casual'
        else:
            tone = 'professional'
        
        return {
            'avg_word_length': round(avg_word_length, 2),
            'avg_sentence_length': round(avg_sentence_length, 2),
            'formality_score': round(avg_formality, 2),
            'common_greeting': common_greeting,
            'common_closing': common_closing,
            'inferred_tone': tone,
            'sample_count': len(features_list)
        }
    
    async def get_style_profile(self) -> Dict[str, Any]:
        """Get user's aggregated style profile."""
        # Get recent style embeddings
        result = await self.db.execute(
            select(StyleEmbedding)
            .where(StyleEmbedding.user_id == self.user.id)
            .order_by(StyleEmbedding.created_at.desc())
            .limit(100)
        )
        embeddings = result.scalars().all()
        
        if not embeddings:
            return {
                'has_style_data': False,
                'message': 'No writing samples available'
            }
        
        # Aggregate features
        features = [e.style_features for e in embeddings if e.style_features]
        aggregated = self._aggregate_style_features(features)
        
        return {
            'has_style_data': True,
            'sample_count': len(embeddings),
            'last_updated': self.user.style_last_updated,
            **aggregated
        }
    
    async def generate_reply(
        self,
        email: Email,
        tone: str = "professional",
        length: str = "medium",
        custom_instructions: str = None
    ) -> Dict[str, Any]:
        """
        Generate a style-matched reply to an email.
        
        Args:
            email: Email to reply to
            tone: Desired tone (professional, casual, formal)
            length: Desired length (short, medium, long)
            custom_instructions: Additional instructions
            
        Returns:
            Generated reply with metadata
        """
        if not self.client:
            return self._generate_fallback_reply(email, tone)
        
        # Get style profile
        style_profile = await self.get_style_profile()
        style_text = self._format_style_for_prompt(style_profile)
        
        # Build prompt
        length_guide = {
            'short': '2-3 sentences',
            'medium': '4-6 sentences',
            'long': '2-3 paragraphs'
        }
        
        prompt = REPLY_GENERATION_PROMPT.format(
            from_email=email.from_email,
            from_name=email.from_name or '',
            subject=email.subject or 'No subject',
            body=(email.body_text or email.snippet or '')[:2000],
            style_profile=style_text,
            tone=tone,
            length=length_guide.get(length, 'medium'),
            custom_instructions=f"\nAdditional instructions: {custom_instructions}" if custom_instructions else ""
        )
        
        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an expert at writing emails that match a specific person's writing style. Generate natural, authentic-sounding replies."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            reply_text = response.choices[0].message.content.strip()
            
            # Calculate style match score
            style_match = await self._calculate_style_match(reply_text, style_profile)
            
            return {
                'reply_text': reply_text,
                'reply_html': f"<p>{reply_text.replace(chr(10), '</p><p>')}</p>",
                'style_match_score': style_match,
                'confidence': 0.8,
                'tone': tone,
                'length': length,
                'alternatives': []
            }
            
        except Exception as e:
            logger.error(f"Reply generation failed: {e}")
            return self._generate_fallback_reply(email, tone)
    
    def _format_style_for_prompt(self, style_profile: Dict) -> str:
        """Format style profile for inclusion in prompt."""
        if not style_profile.get('has_style_data'):
            return "No specific style data available. Use professional business email style."
        
        parts = []
        
        if style_profile.get('inferred_tone'):
            parts.append(f"- General tone: {style_profile['inferred_tone']}")
        
        if style_profile.get('common_greeting'):
            parts.append(f"- Typically starts emails with: {style_profile['common_greeting']}")
        
        if style_profile.get('common_closing'):
            parts.append(f"- Typically ends emails with: {style_profile['common_closing']}")
        
        if style_profile.get('avg_sentence_length'):
            if style_profile['avg_sentence_length'] < 12:
                parts.append("- Uses short, concise sentences")
            elif style_profile['avg_sentence_length'] > 20:
                parts.append("- Uses longer, detailed sentences")
        
        if style_profile.get('formality_score'):
            if style_profile['formality_score'] > 0.7:
                parts.append("- Very formal writing style")
            elif style_profile['formality_score'] < 0.3:
                parts.append("- Casual, conversational style")
        
        return "\n".join(parts) if parts else "Professional business email style"
    
    async def _calculate_style_match(
        self,
        generated_text: str,
        style_profile: Dict
    ) -> float:
        """Calculate how well generated text matches user's style."""
        if not style_profile.get('has_style_data'):
            return 0.7  # Default when no style data
        
        # Extract features from generated text
        generated_features = self._extract_style_features(generated_text)
        
        # Compare features
        score = 0.5  # Base score
        
        # Compare formality
        if style_profile.get('formality_score') and generated_features.get('formality_score'):
            formality_diff = abs(style_profile['formality_score'] - generated_features['formality_score'])
            score += (1 - formality_diff) * 0.2
        
        # Compare sentence length
        if style_profile.get('avg_sentence_length') and generated_features.get('avg_sentence_length'):
            target = style_profile['avg_sentence_length']
            actual = generated_features['avg_sentence_length']
            if target > 0:
                length_ratio = min(actual, target) / max(actual, target)
                score += length_ratio * 0.15
        
        # Check greeting/closing match
        if style_profile.get('common_greeting'):
            if style_profile['common_greeting'].lower() in generated_text.lower()[:50]:
                score += 0.1
        
        if style_profile.get('common_closing'):
            if style_profile['common_closing'].lower() in generated_text.lower()[-100:]:
                score += 0.1
        
        return min(score, 1.0)
    
    def _generate_fallback_reply(self, email: Email, tone: str) -> Dict[str, Any]:
        """Generate a simple fallback reply without LLM."""
        greetings = {
            'professional': 'Hello',
            'formal': 'Dear',
            'casual': 'Hi'
        }
        
        closings = {
            'professional': 'Best regards',
            'formal': 'Sincerely',
            'casual': 'Thanks'
        }
        
        greeting = greetings.get(tone, 'Hello')
        closing = closings.get(tone, 'Best regards')
        
        sender_name = email.from_name.split()[0] if email.from_name else ''
        
        reply = f"{greeting}{' ' + sender_name if sender_name else ''},\n\nThank you for your email. I have received your message and will review it shortly.\n\n{closing}"
        
        return {
            'reply_text': reply,
            'reply_html': f"<p>{reply.replace(chr(10), '</p><p>')}</p>",
            'style_match_score': 0.5,
            'confidence': 0.5,
            'tone': tone,
            'length': 'short',
            'alternatives': []
        }

