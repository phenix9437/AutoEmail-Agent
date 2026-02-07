"""
ML Pipeline - Orchestrates classification, NER, and intent extraction.
"""
import time
from typing import Dict, Any, Optional
import structlog

from app.ml.classifier import EmailClassifier
from app.ml.ner_engine import NEREngine
from app.ml.intent_extractor import IntentExtractor
from app.ml.embeddings import EmbeddingService

logger = structlog.get_logger()


class MLPipeline:
    """
    Orchestrates the complete ML pipeline for email analysis.
    """
    
    def __init__(self):
        self.classifier = EmailClassifier()
        self.ner_engine = NEREngine()
        self.intent_extractor = IntentExtractor()
        self.embedding_service = EmbeddingService()
    
    async def process_email(
        self,
        email_id: int,
        subject: str,
        body: str,
        from_email: str,
        from_name: str = "",
        to_emails: list = None,
        generate_embedding: bool = False
    ) -> Dict[str, Any]:
        """
        Run complete ML pipeline on an email.
        
        Args:
            email_id: Database email ID
            subject: Email subject
            body: Email body text
            from_email: Sender email address
            from_name: Sender name
            to_emails: List of recipient emails
            generate_embedding: Whether to generate email embedding
            
        Returns:
            Complete analysis result
        """
        start_time = time.time()
        
        logger.info("Processing email through ML pipeline", email_id=email_id)
        
        # 1. Classification
        classification = await self.classifier.classify(
            subject=subject,
            body=body,
            from_email=from_email,
            from_name=from_name
        )
        
        # 2. NER
        entities = self.ner_engine.extract_from_email(
            subject=subject,
            body=body,
            from_email=from_email,
            to_emails=to_emails
        )
        
        # 3. Intent extraction
        intent = await self.intent_extractor.extract(
            subject=subject,
            body=body,
            from_email=from_email
        )
        
        # 4. Compute priority score
        priority_score = self.intent_extractor.compute_priority_score(
            urgency_score=intent.get('urgency_score', 0.5),
            category=classification.get('category', 'informational'),
            has_action_items=len(intent.get('action_items', [])) > 0
        )
        
        # 5. Optional embedding
        embedding = None
        if generate_embedding:
            try:
                embedding = await self.embedding_service.embed_email(
                    subject=subject,
                    body=body,
                    from_email=from_email
                )
            except Exception as e:
                logger.warning("Failed to generate embedding", error=str(e))
        
        total_time = int((time.time() - start_time) * 1000)
        
        result = {
            'email_id': email_id,
            
            # Classification
            'category': classification.get('category'),
            'confidence': classification.get('confidence'),
            'category_scores': classification.get('category_scores', {}),
            
            # NER
            'extracted_entities': entities,
            
            # Intent
            'primary_intent': intent.get('primary_intent'),
            'intent_confidence': intent.get('intent_confidence'),
            'extracted_actions': intent.get('action_items', []),
            
            # Urgency and priority
            'urgency_score': intent.get('urgency_score', 0.5),
            'priority_score': priority_score,
            
            # Sentiment
            'sentiment': intent.get('sentiment', 'neutral'),
            'sentiment_score': intent.get('sentiment_score', 0.0),
            
            # Key phrases
            'key_phrases': intent.get('key_phrases', []),
            
            # Embedding
            'embedding': embedding,
            
            # Metadata
            'processing_time_ms': total_time,
            'model_version': classification.get('model_version', 'unknown')
        }
        
        logger.info(
            "Email processed",
            email_id=email_id,
            category=result['category'],
            confidence=result['confidence'],
            processing_time_ms=total_time
        )
        
        return result
    
    async def process_batch(
        self,
        emails: list,
        generate_embeddings: bool = False
    ) -> list:
        """
        Process multiple emails through the pipeline.
        
        Args:
            emails: List of email dicts with id, subject, body, from_email, from_name
            generate_embeddings: Whether to generate embeddings
            
        Returns:
            List of analysis results
        """
        results = []
        
        for email in emails:
            try:
                result = await self.process_email(
                    email_id=email.get('id'),
                    subject=email.get('subject', ''),
                    body=email.get('body_text', ''),
                    from_email=email.get('from_email', ''),
                    from_name=email.get('from_name', ''),
                    to_emails=email.get('to_emails', []),
                    generate_embedding=generate_embeddings
                )
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to process email {email.get('id')}: {e}")
                results.append({
                    'email_id': email.get('id'),
                    'error': str(e)
                })
        
        return results


# Singleton instance
_pipeline_instance = None


def get_ml_pipeline() -> MLPipeline:
    """Get or create ML pipeline instance."""
    global _pipeline_instance
    if _pipeline_instance is None:
        _pipeline_instance = MLPipeline()
    return _pipeline_instance

