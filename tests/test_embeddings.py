
from rag.embeddings import (
    generate_embedding,
    EMBEDDING_DIMENSIONS,
)


def test_generate_embedding():
    text = (
        "PostgreSQL is a relational database "
        "that supports vector similarity search."
    )

    embedding = generate_embedding(text)

    assert isinstance(embedding, list)
    assert len(embedding) == EMBEDDING_DIMENSIONS
    assert all(isinstance(value, float) for value in embedding)

    print("Embedding generated successfully!")
    print("Dimensions:", len(embedding))






from rag.embeddings import generate_embeddings


def test_generate_multiple_embeddings():
    texts = [
        "PostgreSQL is a relational database.",
        "Vector search retrieves semantically similar content.",
        "RAG combines retrieval with language model generation.",
    ]

    embeddings = generate_embeddings(texts)

    assert len(embeddings) == len(texts)

    for embedding in embeddings:
        assert len(embedding) == EMBEDDING_DIMENSIONS
        assert all(isinstance(value, float) for value in embedding)

    print("Batch embeddings generated successfully!")