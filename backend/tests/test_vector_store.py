from uuid import uuid4

import pytest

from app.services import vector_store


@pytest.fixture(autouse=True)
def reset_client():
    vector_store._client = None
    yield
    vector_store._client = None


def test_get_chroma_client_creates_persistent_client(
    monkeypatch,
    tmp_path
):

    calls = []

    class FakeClient:
        pass

    def fake_persistent_client(path):

        calls.append(path)
        return FakeClient()

    monkeypatch.setattr(
        vector_store,
        "CHROMA_DIR",
        tmp_path / "test_chroma"
    )

    monkeypatch.setattr(
        vector_store.chromadb,
        "PersistentClient",
        fake_persistent_client
    )

    client = vector_store.get_chroma_client()

    assert isinstance(client, FakeClient)
    assert (tmp_path / "test_chroma").is_dir()
    assert len(calls) == 1


def test_chroma_client_is_reused(monkeypatch, tmp_path):

    calls = []

    class FakeClient:
        pass

    def fake_persistent_client(path):

        calls.append(path)
        return FakeClient()

    monkeypatch.setattr(
        vector_store,
        "CHROMA_DIR",
        tmp_path / "test_chroma"
    )

    monkeypatch.setattr(
        vector_store.chromadb,
        "PersistentClient",
        fake_persistent_client
    )

    first = vector_store.get_chroma_client()
    second = vector_store.get_chroma_client()

    assert first is second
    assert len(calls) == 1


def test_get_business_collection():

    business_id = uuid4()

    class FakeClient:

        def get_or_create_collection(self, name, metadata):

            assert name == f"business_{business_id.hex}"
            assert metadata == {"hnsw:space": "cosine"}

            return "test-collection"

    client = FakeClient()

    vector_store._client = client

    result = vector_store.get_business_collection(business_id)

    assert result == "test-collection"


def test_store_empty_chunks_returns_zero(monkeypatch):

    def unexpected_collection(*args, **kwargs):
        raise AssertionError("Collection should not be accessed")

    monkeypatch.setattr(
        vector_store,
        "get_business_collection",
        unexpected_collection
    )

    result = vector_store.store_business_chunks(
        uuid4(),
        [],
        [],
        [],
        []
    )

    assert result == 0


def test_reject_mismatched_input_lengths():

    with pytest.raises(ValueError, match="equal lengths"):

        vector_store.store_business_chunks(
            uuid4(),
            ["chunk-1"],
            ["Text"],
            [],
            [{}]
        )


def test_reject_wrong_embedding_dimension():

    with pytest.raises(ValueError, match="384-dimensional"):

        vector_store.store_business_chunks(
            uuid4(),
            ["chunk-1"],
            ["Text"],
            [[0.1, 0.2, 0.3]],
            [{}]
        )


def test_reject_empty_text_chunk():

    with pytest.raises(ValueError, match="cannot be empty"):

        vector_store.store_business_chunks(
            uuid4(),
            ["chunk-1"],
            ["   "],
            [[0.1] * 384],
            [{}]
        )


def test_store_business_chunks_success(monkeypatch):

    captured = {}

    class FakeCollection:

        def upsert(self, ids, documents, embeddings, metadatas):

            captured["ids"] = ids
            captured["documents"] = documents
            captured["embeddings"] = embeddings
            captured["metadatas"] = metadatas

        def count(self):
            return 2

    monkeypatch.setattr(
        vector_store,
        "get_business_collection",
        lambda business_id: FakeCollection()
    )

    business_id = uuid4()

    result = vector_store.store_business_chunks(
        business_id,
        ["chunk-1", "chunk-2"],
        ["First text", "Second text"],
        [[0.1] * 384, [0.2] * 384],
        [{"page": 1}, {"page": 2}]
    )

    assert result == 2
    assert captured["ids"] == ["chunk-1", "chunk-2"]
    assert captured["documents"] == ["First text", "Second text"]
    assert len(captured["embeddings"]) == 2
    assert captured["metadatas"] == [
        {"page": 1},
        {"page": 2}
    ]