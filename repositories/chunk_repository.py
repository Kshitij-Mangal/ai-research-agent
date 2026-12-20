
from collections.abc import Sequence
from math import isfinite
from uuid import UUID

from sqlalchemy import delete

from app.database import SessionLocal
from app.models import DocumentChunk, Report
from rag.chunker import Chunk
from rag.embeddings import EMBEDDING_DIMENSIONS, EMBEDDING_MODEL


class ChunkRepositoryError(Exception):
    """Raised when report chunk storage fails."""


def replace_report_chunks(
    report_id: UUID,
    chunks: Sequence[Chunk],
    embeddings: Sequence[Sequence[float]],
) -> int:
    """
    Replace all chunks belonging to a report.

    The deletion and insertion happen in one transaction.
    If insertion fails, the previous chunks remain unchanged.

    Returns:
        Number of chunks stored.
    """

    if len(chunks) != len(embeddings):
        raise ValueError(
            "Number of chunks must match number of embeddings."
        )

    if not chunks:
        raise ValueError("Cannot store an empty chunk collection.")

    for embedding in embeddings:
        if len(embedding) != EMBEDDING_DIMENSIONS:
            raise ValueError(
                f"Each embedding must contain {EMBEDDING_DIMENSIONS} values."
            )

        if not all(isfinite(value) for value in embedding):
            raise ValueError("Embeddings must contain finite numeric values.")

    try:
        with SessionLocal.begin() as db:

            report = db.get(Report, report_id)

            if report is None:
                raise ValueError("Report not found.")

            # Remove previous chunks so reprocessing is idempotent.
            db.execute(
                delete(DocumentChunk).where(
                    DocumentChunk.report_id == report_id
                )
            )

            document_chunks = []

            for chunk, embedding in zip(chunks, embeddings):

                document_chunk = DocumentChunk(
                    report_id=report_id,
                    chunk_index=chunk.index,
                    content=chunk.text,
                    heading=chunk.heading,
                    word_count=chunk.word_count,
                    embedding=list(embedding),
                    embedding_model=EMBEDDING_MODEL,
                )

                document_chunks.append(document_chunk)

            db.add_all(document_chunks)

        return len(document_chunks)

    except ValueError:
        raise

    except Exception as error:
        raise ChunkRepositoryError(
            f"Failed to store report chunks: {error}"
        ) from error
