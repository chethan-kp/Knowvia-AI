import pytest

from app.services.text_chunker import split_text_into_chunks


def test_empty_text_returns_empty_list():

    assert split_text_into_chunks("") == []
    assert split_text_into_chunks("   ") == []


def test_short_text_returns_single_chunk():

    text = "Knowvia AI is a knowledge assistant."

    chunks = split_text_into_chunks(text)

    assert chunks == [text]


def test_whitespace_is_normalized():

    text = "Knowvia   AI\n\nis a\tknowledge assistant."

    chunks = split_text_into_chunks(text)

    assert chunks == [
        "Knowvia AI is a knowledge assistant."
    ]


def test_long_text_is_split_into_chunks():

    text = " ".join(
        f"word{index}" for index in range(100)
    )

    chunks = split_text_into_chunks(
        text,
        chunk_size=50,
        overlap=10
    )

    assert len(chunks) > 1

    assert all(
        len(chunk) <= 50
        for chunk in chunks
    )

    assert all(
        chunk.strip()
        for chunk in chunks
    )


@pytest.mark.parametrize(
    "chunk_size",
    [0, -1]
)
def test_invalid_chunk_size(chunk_size):

    with pytest.raises(ValueError, match="positive"):
        split_text_into_chunks(
            "Sample text",
            chunk_size=chunk_size
        )


@pytest.mark.parametrize(
    "overlap",
    [-1, 10, 15]
)
def test_invalid_overlap(overlap):

    with pytest.raises(ValueError, match="smaller"):
        split_text_into_chunks(
            "Sample text",
            chunk_size=10,
            overlap=overlap
        )