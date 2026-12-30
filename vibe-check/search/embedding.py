"""A small LlamaIndex embedding class over fastembed (runs locally, no API key).

The published llama-index-embeddings-fastembed package pins a fastembed too old for Python 3.13.
"""
from functools import cached_property

from fastembed import TextEmbedding
from llama_index.core.embeddings import BaseEmbedding

MODEL = "BAAI/bge-small-en-v1.5"
SIZE = 384


class LocalEmbedding(BaseEmbedding):
    model_name: str = MODEL

    @cached_property
    def _model(self) -> TextEmbedding:
        return TextEmbedding(self.model_name)

    def _get_text_embeddings(self, texts: list[str]) -> list[list[float]]:
        return [v.tolist() for v in self._model.embed(texts, batch_size=64)]

    def _get_text_embedding(self, text: str) -> list[float]:
        return self._get_text_embeddings([text])[0]

    # Picks and posts are the same kind of text, so both are embedded the same way.
    _get_query_embedding = _get_text_embedding

    async def _aget_query_embedding(self, query: str) -> list[float]:
        return self._get_text_embedding(query)
