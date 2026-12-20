
from uuid import uuid4
from unittest.mock import MagicMock, patch

import pytest

from rag.chunker import Chunk
from repositories.chunk_repository import (
    replace_report_chunks,
    ChunkRepositoryError,
)


def create_chunks():
    return [
        Chunk(
            index=0,
            text="PostgreSQL supports vector similarity search.",
            heading="Introduction",
            word_count=6,
        ),
        Chunk(
            index=1,
            text="RAG retrieves relevant context before generation.",
            heading="RAG",
            word_count=7,
        ),
    ]


def create_embeddings():
    return [
        [0.1] * 768,
        [0.2] * 768,
    ]


def setup_mock_database():
    """Create a mocked SQLAlchemy transaction and session."""

    session = MagicMock()
    transaction = MagicMock()

    transaction.__enter__.return_value = session

    return session, transaction


def test_successful_chunk_storage():
    session, transaction = setup_mock_database()

    session.get.return_value = MagicMock()

    with patch(
        "repositories.chunk_repository.SessionLocal"
    ) as session_factory:

        session_factory.begin.return_value = transaction

        report_id = uuid4()
        chunks = create_chunks()
        embeddings = create_embeddings()

        result = replace_report_chunks(
            report_id,
            chunks,
            embeddings,
        )

    assert result == 2

    session.get.assert_called_once()
    session.execute.assert_called_once()
    session.add_all.assert_called_once()

    stored_chunks = session.add_all.call_args.args[0]

    assert len(stored_chunks) == 2
    assert stored_chunks[0].report_id == report_id
    assert stored_chunks[0].chunk_index == 0
    assert stored_chunks[0].content == chunks[0].text
    assert stored_chunks[0].embedding == embeddings[0]

    assert stored_chunks[1].chunk_index == 1

    transaction.__exit__.assert_called_once()


def test_report_not_found():
    session, transaction = setup_mock_database()

    session.get.return_value = None

    with patch(
        "repositories.chunk_repository.SessionLocal"
    ) as session_factory:

        session_factory.begin.return_value = transaction

        with pytest.raises(ValueError, match="Report not found"):
            replace_report_chunks(
                uuid4(),
                create_chunks(),
                create_embeddings(),
            )

    session.add_all.assert_not_called()


def test_mismatched_chunks_and_embeddings():
    with patch(
        "repositories.chunk_repository.SessionLocal"
    ) as session_factory:

        with pytest.raises(
            ValueError,
            match="Number of chunks must match",
        ):
            replace_report_chunks(
                uuid4(),
                create_chunks(),
                create_embeddings()[:1],
            )

        session_factory.begin.assert_not_called()


def test_database_failure_during_insertion():
    session, transaction = setup_mock_database()

    session.get.return_value = MagicMock()
    session.add_all.side_effect = RuntimeError("Database unavailable")

    with patch(
        "repositories.chunk_repository.SessionLocal"
    ) as session_factory:

        session_factory.begin.return_value = transaction

        with pytest.raises(
            ChunkRepositoryError,
            match="Failed to store report chunks",
        ):
            replace_report_chunks(
                uuid4(),
                create_chunks(),
                create_embeddings(),
            )

    # The transaction context manager receives the exception,
    # allowing SQLAlchemy to roll back the transaction.
    transaction.__exit__.assert_called_once()
    assert transaction.__exit__.call_args.args[0] is RuntimeError
