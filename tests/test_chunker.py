import pytest

from rag.chunker import chunk_text


def words(n: int, prefix: str = "w") -> str:
    return " ".join(f"{prefix}{i}" for i in range(n))


def test_empty_and_whitespace_input_returns_no_chunks():
    assert chunk_text("") == []
    assert chunk_text("   \n\n  ") == []


@pytest.mark.parametrize(
    ("chunk_size", "overlap"),
    [(0, 0), (-1, 0), (10, -1), (10, 10), (10, 11)],
)
def test_invalid_parameters_raise(chunk_size, overlap):
    with pytest.raises(ValueError):
        chunk_text("some text", chunk_size=chunk_size, overlap=overlap)


def test_short_text_is_a_single_chunk():
    chunks = chunk_text("# Title\n\nShort report.", chunk_size=100, overlap=10)

    assert len(chunks) == 1
    assert chunks[0].index == 0
    assert chunks[0].heading == "Title"


def test_small_sections_are_packed_together():
    text = "## A\none two\n\n## B\nthree four\n\n## C\nfive six"

    chunks = chunk_text(text, chunk_size=100, overlap=10)

    assert len(chunks) == 1
    assert "## C" in chunks[0].text


def test_sections_split_when_budget_is_exceeded():
    text = f"## A\n{words(60)}\n\n## B\n{words(60)}"

    chunks = chunk_text(text, chunk_size=100, overlap=10)

    assert [c.heading for c in chunks] == ["A", "B"]


def test_long_section_uses_overlap_and_respects_size():
    chunks = chunk_text(words(250), chunk_size=100, overlap=20)

    assert all(c.word_count <= 100 for c in chunks)
    first_tail = chunks[0].text.split()[-20:]
    second_head = chunks[1].text.split()[:20]
    assert first_tail == second_head


def test_no_words_are_lost_in_long_section():
    original = words(250)

    chunks = chunk_text(original, chunk_size=100, overlap=20)

    seen = {w for c in chunks for w in c.text.split()}
    assert seen == set(original.split())


def test_zero_overlap_creates_disjoint_chunks():
    chunks = chunk_text(words(200), chunk_size=100, overlap=0)

    assert len(chunks) == 2
    assert not set(chunks[0].text.split()) & set(chunks[1].text.split())


def test_headings_inside_code_blocks_are_ignored():
    text = "## Real\nintro\n```\n# not a heading\n```\nmore"

    chunks = chunk_text(text, chunk_size=100, overlap=10)

    assert len(chunks) == 1
    assert chunks[0].heading == "Real"


def test_markdown_table_newlines_are_preserved():
    table = "| a | b |\n|---|---|\n| 1 | 2 |"

    chunks = chunk_text(f"## Data\n{table}", chunk_size=100, overlap=10)

    assert table in chunks[0].text


def test_indexes_are_sequential():
    chunks = chunk_text(words(500), chunk_size=100, overlap=10)

    assert [c.index for c in chunks] == list(range(len(chunks)))
