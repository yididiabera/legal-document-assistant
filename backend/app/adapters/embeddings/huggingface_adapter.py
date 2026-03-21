from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings


class HuggingFaceEmbeddingAdapter:
    def __init__(self, model_name: str):
        self._client = _get_embedding_client(model_name)

    def embed_query(self, text: str) -> list[float]:
        return self._client.embed_query(text)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._client.embed_documents(texts)


@lru_cache(maxsize=4)
def _get_embedding_client(model_name: str) -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(model_name=model_name, model_kwargs={"device": "cpu"})
