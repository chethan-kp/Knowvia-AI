from uuid import uuid4

import pytest

from app.services import retrieval_service


def test_reject_empty_search_query():

    with pytest.raises(ValueError, match="cannot be empty"):
        retrieval_service.search_business_knowledge(
            uuid4(),
            "   "
        )


@pytest.mark.parametrize("top_k", [0, -1, 21])
def test_reject_invalid_top_k(top_k):

    with pytest.raises(ValueError, match="top_k"):
        retrieval_service.search_business_knowledge(
            uuid4(),
            "Search question",
            top_k=top_k
        )


def test_empty_collection_returns_empty_list(monkeypatch):

    class FakeCollection:

        def count(self):
            return 0

    monkeypatch.setattr(
        retrieval_service,
        "get_business_collection",
        lambda business_id: FakeCollection()
    )

    def unexpected_embedding(text):
        raise AssertionError("Embedding should not be generated")

    monkeypatch.setattr(
        retrieval_service,
        "generate_embedding",
        unexpected_embedding
    )

    result = retrieval_service.search_business_knowledge(
        uuid4(),
        "What products are available?"
    )

    assert result == []


def test_successful_knowledge_retrieval(monkeypatch):

    captured = {}

    class FakeCollection:

        def count(self):
            return 3

        def query(self, **kwargs):

            captured.update(kwargs)

            return {
                "ids": [["chunk-1", "chunk-2"]],
                "documents": [[
                    "First knowledge result",
                    "Second knowledge result"
                ]],
                "metadatas": [[
                    {"page": 1},
                    {"page": 2}
                ]],
                "distances": [[0.1, 0.25]]
            }

    monkeypatch.setattr(
        retrieval_service,
        "get_business_collection",
        lambda business_id: FakeCollection()
    )

    monkeypatch.setattr(
        retrieval_service,
        "generate_embedding",
        lambda text: [0.1] * 384
    )

    result = retrieval_service.search_business_knowledge(
        uuid4(),
        "What products are available?",
        top_k=5
    )

    assert len(result) == 2

    assert result[0]["chunk_id"] == "chunk-1"
    assert result[0]["content"] == "First knowledge result"
    assert result[0]["metadata"] == {"page": 1}
    assert result[0]["similarity"] == 0.9

    assert result[1]["similarity"] == 0.75

    assert captured["n_results"] == 3
    assert len(captured["query_embeddings"]) == 1


def test_retrieval_limits_results_to_top_k(monkeypatch):

    captured = {}

    class FakeCollection:

        def count(self):
            return 10

        def query(self, **kwargs):

            captured.update(kwargs)

            return {
                "ids": [["chunk-1"]],
                "documents": [["Knowledge result"]],
                "metadatas": [[None]],
                "distances": [[0.2]]
            }

    monkeypatch.setattr(
        retrieval_service,
        "get_business_collection",
        lambda business_id: FakeCollection()
    )

    monkeypatch.setattr(
        retrieval_service,
        "generate_embedding",
        lambda text: [0.1] * 384
    )

    result = retrieval_service.search_business_knowledge(
        uuid4(),
        "Find relevant information",
        top_k=2
    )

    assert captured["n_results"] == 2
    assert result[0]["metadata"] == {}