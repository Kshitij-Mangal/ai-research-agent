
from sqlalchemy import select

from app.database import SessionLocal
from app.models import DocumentChunk


def search_similar_chunks(
    query_embedding: list[float],
    limit: int = 3,
) -> list[dict]:
    """
    Find the most relevant document chunks using cosine similarity.
    """

    if len(query_embedding) != 768:
        raise ValueError("Query embedding must contain 768 values.")

    if limit <= 0:
        raise ValueError("Limit must be greater than zero.")

    distance = DocumentChunk.embedding.cosine_distance(query_embedding)

    statement = (
        select(DocumentChunk, distance.label("distance"))
        .order_by(distance)
        .limit(limit)
    )

    with SessionLocal() as db:
        results = db.execute(statement).all()

        return [
            {
                "chunk_id": str(chunk.id),
                "report_id": str(chunk.report_id),
                "content": chunk.content,
                "heading": chunk.heading,
                "similarity": round(1 - distance_value, 4),
            }
            for chunk, distance_value in results
        ]
