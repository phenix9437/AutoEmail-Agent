"""
Embedding Service for text embeddings using OpenAI.
Used for style learning and semantic similarity.
"""
import json
from typing import List, Dict, Any, Optional
import numpy as np
import structlog
from openai import AsyncOpenAI

from app.core.config import settings
from app.utils.exceptions import MLPipelineError

logger = structlog.get_logger()


class EmbeddingService:
    """
    Service for generating text embeddings using OpenAI.
    """
    
    def __init__(self):
        if not settings.OPENAI_API_KEY:
            logger.warning("OpenAI API key not configured, embeddings will not work")
            self.client = None
        else:
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        
        self.model = "text-embedding-3-small"
        self.dimension = 1536
    
    async def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        if not self.client:
            raise MLPipelineError("OpenAI client not configured")
        
        if not text or not text.strip():
            return [0.0] * self.dimension
        
        try:
            # Truncate text if too long (max ~8000 tokens)
            max_chars = 30000
            if len(text) > max_chars:
                text = text[:max_chars]
            
            response = await self.client.embeddings.create(
                model=self.model,
                input=text,
                encoding_format="float"
            )
            
            embedding = response.data[0].embedding
            
            logger.debug("Text embedded", length=len(text), embedding_dim=len(embedding))
            
            return embedding
            
        except Exception as e:
            logger.error("Embedding failed", error=str(e))
            raise MLPipelineError(f"Failed to generate embedding: {str(e)}")
    
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        if not self.client:
            raise MLPipelineError("OpenAI client not configured")
        
        if not texts:
            return []
        
        try:
            # Filter empty texts and truncate
            max_chars = 30000
            processed_texts = [
                t[:max_chars] if t and t.strip() else " "
                for t in texts
            ]
            
            # Batch embed (API supports up to 2048 inputs)
            batch_size = 100
            all_embeddings = []
            
            for i in range(0, len(processed_texts), batch_size):
                batch = processed_texts[i:i + batch_size]
                
                response = await self.client.embeddings.create(
                    model=self.model,
                    input=batch,
                    encoding_format="float"
                )
                
                # Sort by index to maintain order
                sorted_data = sorted(response.data, key=lambda x: x.index)
                batch_embeddings = [item.embedding for item in sorted_data]
                all_embeddings.extend(batch_embeddings)
            
            logger.info("Batch embeddings generated", count=len(all_embeddings))
            
            return all_embeddings
            
        except Exception as e:
            logger.error("Batch embedding failed", error=str(e))
            raise MLPipelineError(f"Failed to generate embeddings: {str(e)}")
    
    def cosine_similarity(
        self,
        embedding1: List[float],
        embedding2: List[float]
    ) -> float:
        """
        Calculate cosine similarity between two embeddings.
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Cosine similarity score (-1 to 1)
        """
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    def average_embeddings(self, embeddings: List[List[float]]) -> List[float]:
        """
        Calculate average of multiple embeddings.
        
        Args:
            embeddings: List of embedding vectors
            
        Returns:
            Average embedding vector
        """
        if not embeddings:
            return [0.0] * self.dimension
        
        arr = np.array(embeddings)
        avg = np.mean(arr, axis=0)
        
        return avg.tolist()
    
    def weighted_average_embeddings(
        self,
        embeddings: List[List[float]],
        weights: List[float]
    ) -> List[float]:
        """
        Calculate weighted average of embeddings.
        
        Args:
            embeddings: List of embedding vectors
            weights: Weights for each embedding
            
        Returns:
            Weighted average embedding
        """
        if not embeddings:
            return [0.0] * self.dimension
        
        if len(embeddings) != len(weights):
            raise ValueError("Number of embeddings must match number of weights")
        
        arr = np.array(embeddings)
        weights_arr = np.array(weights)
        
        # Normalize weights
        weights_arr = weights_arr / np.sum(weights_arr)
        
        # Weighted average
        weighted_avg = np.average(arr, axis=0, weights=weights_arr)
        
        return weighted_avg.tolist()
    
    async def find_most_similar(
        self,
        query_embedding: List[float],
        candidate_embeddings: List[List[float]],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Find most similar embeddings to a query.
        
        Args:
            query_embedding: Query embedding vector
            candidate_embeddings: List of candidate embedding vectors
            top_k: Number of top results to return
            
        Returns:
            List of {index, similarity} dicts sorted by similarity
        """
        similarities = []
        
        for i, candidate in enumerate(candidate_embeddings):
            sim = self.cosine_similarity(query_embedding, candidate)
            similarities.append({'index': i, 'similarity': sim})
        
        # Sort by similarity descending
        similarities.sort(key=lambda x: x['similarity'], reverse=True)
        
        return similarities[:top_k]
    
    async def embed_email(
        self,
        subject: str,
        body: str,
        from_email: str = None
    ) -> List[float]:
        """
        Generate embedding for an email.
        
        Args:
            subject: Email subject
            body: Email body
            from_email: Sender email (optional context)
            
        Returns:
            Email embedding vector
        """
        # Construct email text for embedding
        parts = []
        
        if subject:
            parts.append(f"Subject: {subject}")
        
        if from_email:
            parts.append(f"From: {from_email}")
        
        if body:
            parts.append(f"Body: {body}")
        
        text = "\n".join(parts)
        
        return await self.embed_text(text)

