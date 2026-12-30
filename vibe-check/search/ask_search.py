"""The retrieval half of Ask: find the community answers most likely to help with a question.

    python ask_search.py                                  builds the index (run index.py first)
    python ask_search.py "why does my cat stare at me"    shows what it finds

1. Find questions with a similar meaning (LlamaIndex). Titles count extra, because people
   search in short phrases and titles are short phrases.
2. Split those questions' answers into passages, and re-rank the passages with a
   cross-encoder, which reads the search and the passage together.

evaluate_search.py shows why step 1 has no keyword search or re-ranking: neither helped.
"""
import json
import re
import sys
from collections import defaultdict
from functools import cached_property

import faiss
import numpy as np
from fastembed.rerank.cross_encoder import TextCrossEncoder
from llama_index.core import StorageContext, VectorStoreIndex, load_index_from_storage
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import TextNode
from llama_index.vector_stores.faiss import FaissVectorStore

from embedding import SIZE, LocalEmbedding
from index import DATA, load_questions
from recommend import Recommender

RERANK_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"
QUESTIONS, PASSAGES = 5, 5


def build():
    questions = load_questions()
    titles = DATA / "title_vectors.npy"
    if not titles.exists():
        vectors = LocalEmbedding().get_text_embedding_batch([q["title"] for q in questions.values()], show_progress=True)
        np.save(titles, np.array(vectors, dtype="float32"))
    full = np.vstack([np.load(p) for p in sorted((DATA / "vectors").glob("*.npy"))])
    # Averaging the two vectors gives the same ranking as averaging the two searches' scores.
    both = (full + np.load(titles)) / 2
    nodes = [TextNode(id_=i, text=q["title"], embedding=v.tolist()) for (i, q), v in zip(questions.items(), both)]
    store = StorageContext.from_defaults(vector_store=FaissVectorStore(faiss_index=faiss.IndexFlatIP(SIZE)))
    VectorStoreIndex(nodes, storage_context=store, embed_model=LocalEmbedding()).storage_context.persist(DATA / "ask_index")
    print(f"Indexed {len(nodes):,} questions for Ask")


class AskSearch(Recommender):
    @cached_property
    def titled(self):
        """Search by meaning, with extra weight on titles."""
        folder = str(DATA / "ask_index")
        store = StorageContext.from_defaults(vector_store=FaissVectorStore.from_persist_dir(folder), persist_dir=folder)
        return load_index_from_storage(store, embed_model=LocalEmbedding()).as_retriever(similarity_top_k=50)

    @cached_property
    def reranker(self) -> TextCrossEncoder:
        return TextCrossEncoder(RERANK_MODEL)

    @cached_property
    def answers(self) -> dict[str, list[dict]]:
        found = defaultdict(list)
        with open(DATA / "answers.jsonl") as f:
            for a in map(json.loads, f):
                found[a["question"]].append(a)
        return found

    @cached_property
    def splitter(self) -> SentenceSplitter:
        return SentenceSplitter(chunk_size=220, chunk_overlap=30)

    def rerank(self, query: str, texts: list[str]) -> list[tuple[int, float]]:
        """Positions of the texts, best first, with their scores."""
        scores = [float(s) for s in self.reranker.rerank(query, texts)] if texts else []
        return sorted(enumerate(scores), key=lambda x: -x[1])

    def similar_questions(self, query: str, k: int = QUESTIONS) -> list[str]:
        return self.search(self.titled, query)[:k]

    def passages(self, query: str, k: int = PASSAGES) -> list[dict]:
        """The best passages, each with the question it answered and a link to its source."""
        pool = []
        for qid in self.similar_questions(query):
            for a in self.answers.get(qid, []):
                for text in self.splitter.split_text(a["text"]):
                    if len(re.findall(r"\w+", text)) >= 8:
                        pool.append({**{key: a[key] for key in ("url", "author", "author_url", "score", "accepted")}, "site": self.questions[qid]["site"], "question": self.questions[qid]["title"], "question_id": qid, "text": text})
        ranked = self.rerank(query, [f"{p['question']} {p['text']}" for p in pool])
        return [{**pool[i], "relevance": round(score, 2)} for i, score in ranked[:k]]


if __name__ == "__main__":
    if not sys.argv[1:]:
        build()
    for p in AskSearch().passages(" ".join(sys.argv[1:])) if sys.argv[1:] else []:
        print(f"\n[{p['relevance']}] {p['question']} ({p['site']})\n{p['text']}\n{p['url']} by {p['author']}")
