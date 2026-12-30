"""Build the search indexes with LlamaIndex: one by meaning (vectors) and one by keyword (BM25).

    python index.py
"""
import json
import time
from pathlib import Path

import faiss
import numpy as np
from llama_index.core import StorageContext, VectorStoreIndex, load_index_from_storage
from llama_index.core.schema import TextNode
from llama_index.retrievers.bm25 import BM25Retriever
from llama_index.vector_stores.faiss import FaissVectorStore

from embedding import SIZE, LocalEmbedding

DATA = Path(__file__).parent / "data"


def search_text(q: dict) -> str:
    """What gets indexed: the title and tags carry most of the meaning, plus the opening lines."""
    return f"{q['title']}\n{', '.join(t.replace('-', ' ') for t in q['tags'])}\n{q['body'][:250]}"


def load_questions() -> dict[str, dict]:
    with open(DATA / "questions.jsonl") as f:
        return {q["id"]: q for q in map(json.loads, f)}


def embed_all(questions: list[dict]) -> np.ndarray:
    """Embed every question, saving as it goes so an interrupted run can continue."""
    file, chunk, model = DATA / "vectors", 2048, LocalEmbedding()
    file.mkdir(exist_ok=True)
    started, parts = time.time(), []
    for i in range(0, len(questions), chunk):
        part = file / f"{i:06d}.npy"
        if not part.exists():
            np.save(part, np.array(model.get_text_embedding_batch([search_text(q) for q in questions[i : i + chunk]]), dtype="float32"))
            print(f"{min(i + chunk, len(questions)):,}/{len(questions):,} in {time.time() - started:.0f}s", flush=True)
        parts.append(np.load(part))
    return np.vstack(parts)


def build():
    questions = list(load_questions().values())
    vectors = embed_all(questions)
    nodes = [
        TextNode(id_=q["id"], text=search_text(q), embedding=v.tolist(), metadata={"site": q["site"]}, excluded_embed_metadata_keys=["site"])
        for q, v in zip(questions, vectors)
    ]
    store = StorageContext.from_defaults(vector_store=FaissVectorStore(faiss_index=faiss.IndexFlatIP(SIZE)))
    VectorStoreIndex(nodes, storage_context=store, embed_model=LocalEmbedding()).storage_context.persist(DATA / "index")
    BM25Retriever.from_defaults(nodes=nodes, similarity_top_k=50).persist(str(DATA / "bm25"))
    print(f"Indexed {len(nodes):,} questions")


def load(top_k: int = 50):
    """The two retrievers, ready to search."""
    store = StorageContext.from_defaults(vector_store=FaissVectorStore.from_persist_dir(str(DATA / "index")), persist_dir=str(DATA / "index"))
    vector = load_index_from_storage(store, embed_model=LocalEmbedding()).as_retriever(similarity_top_k=top_k)
    keyword = BM25Retriever.from_persist_dir(str(DATA / "bm25"))
    keyword.similarity_top_k = top_k
    return vector, keyword


if __name__ == "__main__":
    build()
