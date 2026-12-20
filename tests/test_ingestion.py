
from uuid import uuid4
from unittest.mock import MagicMock, patch
from rag.embeddings import EmbeddingError
from repositories.chunk_repository import ChunkRepositoryError

import pytest

from rag.ingestion import (
    ingest_report,
    IngestionError,
    ReportNotFoundError,
)


def setup_database_mock(report_content="Sample research report"):
    db = MagicMock()
    db.__enter__.return_value = db

    report = MagicMock()
    report.content = report_content

    db.get.return_value = report

    return db


def test_successful_ingestion():
    db = setup_database_mock()
    report_id = uuid4()

    fake_embeddings = [[0.1] * 768, [0.2] * 768]

    with (
        patch("rag.ingestion.SessionLocal", return_value=db),
        patch("rag.ingestion.chunk_text") as mock_chunker,
        patch("rag.ingestion.generate_embeddings") as mock_embeddings,
        patch("rag.ingestion.replace_report_chunks") as mock_storage,
    ):
        mock_chunker.return_value = [
            MagicMock(text="First chunk"),
            MagicMock(text="Second chunk"),
        ]

        mock_embeddings.return_value = fake_embeddings
        mock_storage.return_value = 2

        result = ingest_report(report_id)

    assert result == 2
    mock_chunker.assert_called_once_with("Sample research report")
    mock_embeddings.assert_called_once_with(
        ["First chunk", "Second chunk"]
    )
    mock_storage.assert_called_once()


def test_report_not_found():
    db = MagicMock()
    db.__enter__.return_value = db
    db.get.return_value = None

    with (
        patch("rag.ingestion.SessionLocal", return_value=db),
        pytest.raises(ReportNotFoundError),
    ):
        ingest_report(uuid4())


def test_empty_report_chunks():
    db = setup_database_mock()

    with (
        patch("rag.ingestion.SessionLocal", return_value=db),
        patch("rag.ingestion.chunk_text", return_value=[]),
        pytest.raises(IngestionError, match="no content"),
    ):
        ingest_report(uuid4())


def test_embedding_failure():
    db = setup_database_mock()

    with (
        patch("rag.ingestion.SessionLocal", return_value=db),
        patch(
            "rag.ingestion.chunk_text",
            return_value=[MagicMock(text="Research content")],
        ),
        patch(
            "rag.ingestion.generate_embeddings",
            side_effect=EmbeddingError("API unavailable"),
        ),
        pytest.raises(IngestionError, match="embeddings"),
    ):
        ingest_report(uuid4())


def test_storage_failure():
    db = setup_database_mock()

    with (
        patch("rag.ingestion.SessionLocal", return_value=db),
        patch(
            "rag.ingestion.chunk_text",
            return_value=[MagicMock(text="Research content")],
        ),
        patch(
            "rag.ingestion.generate_embeddings",
            return_value=[[0.1] * 768],
        ),
        patch(
            "rag.ingestion.replace_report_chunks",
            side_effect=ChunkRepositoryError("Database unavailable"),
        ),
        pytest.raises(IngestionError, match="store"),
    ):
        ingest_report(uuid4())
