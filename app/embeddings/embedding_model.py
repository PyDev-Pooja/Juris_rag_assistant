# app/embeddings/embedder.py

from typing import List
from sentence_transformers import SentenceTransformer
from app.config import settings


class TextEmbedder:
    _instance = None

    def __init__(self, model_name: str = None):
        model_to_load = model_name or settings.EMBEDDING_MODEL_NAME
        self.model = SentenceTransformer(model_to_load)
        self.dimension = (
    self.model.get_embedding_dimension()
    if hasattr(self.model, "get_embedding_dimension")
    else self.model.get_sentence_embedding_dimension()
)

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def embed_texts(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        if not texts:
            return []
        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=True,
            normalize_embeddings=True
        )
        return embeddings.tolist()

    def embed_query(self, query: str) -> List[float]:
        return self.model.encode(query, normalize_embeddings=True).tolist()