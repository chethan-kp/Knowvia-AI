import pytest

from app.services import embedding_service


@pytest.fixture(autouse=True)
def reset_model():
    embedding_service._model = None
    yield
    embedding_service._model = None


class FakeArray:

    def tolist(self):
        return [0.1, 0.2, 0.3]


class FakeBatch:

    def tolist(self):
        return [
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6]
        ]


def test_get_embedding_model_loads_once(monkeypatch):

    calls = []

    class FakeModel:

        def __init__(self, model_name, device):
            calls.append((model_name, device))

    monkeypatch.setattr(
        embedding_service,
        "SentenceTransformer",
        FakeModel
    )

    first = embedding_service.get_embedding_model()
    second = embedding_service.get_embedding_model()

    assert first is second
    assert len(calls) == 1
    assert calls[0] == (
        embedding_service.MODEL_NAME,
        "cpu"
    )


def test_generate_single_embedding(monkeypatch):

    class FakeModel:

        def encode(self, text, **kwargs):
            assert text == "Knowvia AI"
            assert kwargs["normalize_embeddings"] is True
            return FakeArray()

    monkeypatch.setattr(
        embedding_service,
        "get_embedding_model",
        lambda: FakeModel()
    )

    result = embedding_service.generate_embedding("Knowvia AI")

    assert result == [0.1, 0.2, 0.3]


@pytest.mark.parametrize("text", ["", "   ", "\n"])
def test_single_embedding_rejects_empty_text(text):

    with pytest.raises(ValueError, match="empty"):
        embedding_service.generate_embedding(text)


def test_generate_multiple_embeddings(monkeypatch):

    class FakeModel:

        def encode(self, texts, **kwargs):
            assert texts == ["First chunk", "Second chunk"]
            assert kwargs["batch_size"] == 16
            assert kwargs["normalize_embeddings"] is True
            assert kwargs["show_progress_bar"] is False

            return FakeBatch()

    monkeypatch.setattr(
        embedding_service,
        "get_embedding_model",
        lambda: FakeModel()
    )

    result = embedding_service.generate_embeddings(
        ["First chunk", "Second chunk"]
    )

    assert result == [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6]
    ]


def test_empty_embedding_list_returns_empty_list():

    assert embedding_service.generate_embeddings([]) == []


def test_multiple_embeddings_reject_empty_text():

    with pytest.raises(ValueError, match="non-empty"):
        embedding_service.generate_embeddings(
            ["Valid text", "   "]
        )