
import os

from google import genai
from google.genai import types
from dotenv import load_dotenv


EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIMENSIONS = 768


class EmbeddingError(Exception):
    """Raised when embedding generation fails."""


def get_embedding_client() -> genai.Client:
    """Create a Gemini client using the configured API key."""

    load_dotenv()

    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise EmbeddingError(
            "Google API key not configured. "
            "Set GOOGLE_API_KEY or GEMINI_API_KEY in .env."
        )

    return genai.Client(api_key=api_key)


def generate_embedding(text: str) -> list[float]:
    """
    Generate a document embedding using Gemini.

    Returns:
        A list containing 768 floating-point values.

    Raises:
        ValueError: If input text is empty.
        EmbeddingError: If embedding generation fails.
    """

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Embedding input cannot be empty.")

    try:
        client = get_embedding_client()

        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=text,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT",
                output_dimensionality=EMBEDDING_DIMENSIONS,
            ),
        )

        if not response.embeddings:
            raise EmbeddingError("Gemini returned no embeddings.")

        embedding = response.embeddings[0].values

        if embedding is None or len(embedding) != EMBEDDING_DIMENSIONS:
            raise EmbeddingError(
                "Invalid embedding dimensions returned by Gemini."
            )

        return embedding

    except EmbeddingError:
        raise

    except Exception as error:
        raise EmbeddingError(
            f"Failed to generate embedding: {error}"
        ) from error





def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Generate embeddings for multiple document chunks in one API request.

    Returns:
        A list of 768-dimensional embedding vectors, in input order.
    """

    if not texts:
        return []

    if any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("All embedding inputs must be non-empty strings.")

    try:
        client = get_embedding_client()

        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=texts,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT",
                output_dimensionality=EMBEDDING_DIMENSIONS,
            ),
        )

        if not response.embeddings:
            raise EmbeddingError("Gemini returned no embeddings.")

        if len(response.embeddings) != len(texts):
            raise EmbeddingError(
                "Number of returned embeddings does not match input texts."
            )

        embeddings = []

        for item in response.embeddings:
            embedding = item.values

            if embedding is None or len(embedding) != EMBEDDING_DIMENSIONS:
                raise EmbeddingError(
                    "Invalid embedding dimensions returned by Gemini."
                )

            embeddings.append(embedding)

        return embeddings

    except EmbeddingError:
        raise

    except Exception as error:
        raise EmbeddingError(
            f"Failed to generate batch embeddings: {error}"
        ) from error





def generate_query_embedding(query: str) -> list[float]:
    """Generate an embedding for a semantic search query."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty.")

    try:
        client = get_embedding_client()

        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=query,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=EMBEDDING_DIMENSIONS,
            ),
        )

        if not response.embeddings:
            raise EmbeddingError("Gemini returned no embeddings.")

        embedding = response.embeddings[0].values

        if embedding is None or len(embedding) != EMBEDDING_DIMENSIONS:
            raise EmbeddingError("Invalid query embedding dimensions.")

        return embedding

    except EmbeddingError:
        raise

    except Exception as error:
        raise EmbeddingError(
            f"Failed to generate query embedding: {error}"
        ) from error

