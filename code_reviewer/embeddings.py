import logging
from typing import List, Optional

import numpy as np
from tenacity import retry, stop_after_attempt, wait_exponential

from code_reviewer.config import (
    COHERE_API_KEY,
    COHERE_EMBEDDING_MODEL,
    EMBEDDING_PROVIDER,
)

logger = logging.getLogger(__name__)

# Initialize Cohere client lazily
_cohere_client = None


def _get_cohere_client():
    global _cohere_client
    if _cohere_client is None:
        import cohere
        if not COHERE_API_KEY:
            raise RuntimeError("COHERE_API_KEY is not set. Export it or add it to .env.")
        _cohere_client = cohere.Client(api_key=COHERE_API_KEY)
        logger.info(f"Cohere client initialized with model: {COHERE_EMBEDDING_MODEL}")
    return _cohere_client


def _chunk_text(text: str, max_chars: int = 4000) -> List[str]:
    """Naive chunking by characters to avoid overly long inputs."""
    text = text.strip()
    if len(text) <= max_chars:
        return [text]
    return [text[i : i + max_chars] for i in range(0, len(text), max_chars)]


@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, max=60),
    reraise=True,
)
def _embed_batch_cohere(inputs: List[str]) -> np.ndarray:
    """Call Cohere embeddings API. Returns shape (n, d)."""
    client = _get_cohere_client()
    response = client.embed(
        texts=inputs,
        model=COHERE_EMBEDDING_MODEL,
        input_type="search_document",  # Required for v3 models
    )
    arr = np.array(response.embeddings, dtype="float32")
    return arr


def _embed_batch(inputs: List[str]) -> np.ndarray:
    """Generate embeddings using Cohere."""
    return _embed_batch_cohere(inputs)


def generate_embeddings(text: str) -> Optional[np.ndarray]:
    """Generate embeddings using Cohere.

    Args:
        text: The input text to generate embeddings for

    Returns:
        numpy array of embeddings or None if generation fails
    """
    try:
        _get_cohere_client()
    except RuntimeError as e:
        logger.error(str(e))
        return None

    if not text or not text.strip():
        logger.warning("Empty text provided for embedding generation")
        return None

    try:
        logger.debug(f"Generating embeddings for text of length: {len(text)}")

        chunks = _chunk_text(text, max_chars=4000)
        vecs = _embed_batch(chunks)  # shape (n, d)

        # Average chunk embeddings for a stable single vector
        avg = np.mean(vecs, axis=0, dtype=np.float32).reshape(1, -1)
        logger.debug(f"Successfully generated embeddings with shape: {avg.shape}")
        return avg

    except Exception as e:
        logger.error(f"Failed to generate embeddings: {e}")
        return None
