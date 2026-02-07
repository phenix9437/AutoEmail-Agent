# ML/NLP Pipeline package
from app.ml.classifier import EmailClassifier
from app.ml.ner_engine import NEREngine
from app.ml.intent_extractor import IntentExtractor
from app.ml.embeddings import EmbeddingService

__all__ = [
    "EmailClassifier",
    "NEREngine", 
    "IntentExtractor",
    "EmbeddingService"
]

