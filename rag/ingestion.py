
"""Report ingestion orchestration for the RAG pipeline."""

import logging
from uuid import UUID

from app.database import SessionLocal
from app.models import Report
from rag.chunker import chunk_text
from rag.embeddings import generate_embeddings, EmbeddingError
from repositories.chunk_repository import (
    replace_report_chunks,
    ChunkRepositoryError,
)


logger = logging.getLogger(__name__)


class IngestionError(Exception):
    """Raised when report ingestion fails."""


class ReportNotFoundError(IngestionError):
    """Raised when the requested report does not exist."""


def ingest_report(report_id: UUID) -> int:
    """
    Chunk a saved report, generate embeddings and store them.

    Returns:
        Number of chunks successfully stored.
    """

    # Step 1: Fetch report content and release DB connection.
    try:
        with SessionLocal() as db:
            report = db.get(Report, report_id)

            if report is None:
                raise ReportNotFoundError(
                    f"Report not found: {report_id}"
                )

            report_content = report.content

    except ReportNotFoundError:
        raise

    except Exception as error:
        logger.exception("Failed to fetch report %s", report_id)
        raise IngestionError(
            "Unable to fetch report from database."
        ) from error

    # Step 2: Chunk report content.
    chunks = chunk_text(report_content)

    if not chunks:
        raise IngestionError(
            "Report contains no content to ingest."
        )

    logger.info(
        "Generated %d chunks for report %s",
        len(chunks),
        report_id,
    )

    # Step 3: Generate embeddings.
    try:
        embeddings = generate_embeddings(
            [chunk.text for chunk in chunks]
        )

    except (EmbeddingError, ValueError) as error:
        logger.exception(
            "Embedding generation failed for report %s",
            report_id,
        )
        raise IngestionError(
            "Failed to generate report embeddings."
        ) from error

    # Step 4: Persist chunks and embeddings atomically.
    try:
        stored_count = replace_report_chunks(
            report_id=report_id,
            chunks=chunks,
            embeddings=embeddings,
        )

    except (ChunkRepositoryError, ValueError) as error:
        logger.exception(
            "Chunk storage failed for report %s",
            report_id,
        )
        raise IngestionError(
            "Failed to store report chunks."
        ) from error

    logger.info(
        "Successfully ingested report %s: %d chunks stored",
        report_id,
        stored_count,
    )

    return stored_count
