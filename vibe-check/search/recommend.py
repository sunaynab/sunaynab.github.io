"""Turn a few picked posts into a first feed.

    python recommend.py "Hand-cut dovetails, attempt number 14" "My cat learned to open the fridge"
"""
import math
import sys
from collections import defaultdict

from llama_index.core.llms import MockLLM
from llama_index.core.retrievers import QueryFusionRetriever
from llama_index.core.schema import QueryBundle

from index import load, load_questions, search_text

POPULARITY = 0.05  # chosen on the tuning group in evaluate.py
EXPLORE = 2  # slots in the feed for communities outside the picks


def merge(rankings: list[list[str]]) -> dict[str, float]:
    """Reciprocal rank fusion: a post near the top of several lists beats one at the top of a single list."""
    scores: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, qid in enumerate(ranking):
            scores[qid] += 1 / (60 + rank)
    return scores


class Recommender:
    def __init__(self):
        self.questions = load_questions()
        self.by_popularity = sorted(self.questions, key=lambda q: -self.questions[q]["score"])
        self.meaning, self.keyword = load()
        self.both = QueryFusionRetriever(
            [self.meaning, self.keyword], mode="reciprocal_rerank", num_queries=1, similarity_top_k=50, use_async=False,
            llm=MockLLM(),  # only used to rewrite queries, which num_queries=1 turns off
        )

    def search(self, retriever, text: str, vector: list[float] | None = None) -> list[str]:
        return [n.node.node_id for n in retriever.retrieve(QueryBundle(text, embedding=vector))]

    def rank(self, rankings: list[list[str]], skip: set[str], k: int = 10, popularity: float = POPULARITY) -> list[str]:
        """Merge one ranking per pick, with a small nudge for posts the community liked."""
        scores = merge(rankings)
        final = {q: s * (1 + popularity * math.log1p(self.questions[q]["score"])) for q, s in scores.items() if q not in skip}
        return sorted(final, key=final.get, reverse=True)[:k]

    def explore(self, matched: list[str], skip: set[str], slots: int = EXPLORE) -> list[str]:
        """Swap the last few matches for well-liked posts from communities the feed doesn't have yet."""
        seen = {self.questions[q]["site"] for q in [*matched, *skip] if q in self.questions}
        fresh = []
        for q in self.by_popularity:
            if len(fresh) == slots:
                break
            if self.questions[q]["site"] not in seen:
                fresh.append(q)
                seen.add(self.questions[q]["site"])
        return matched[: len(matched) - len(fresh)] + fresh

    def recommend(self, picks: list[str], k: int = 10) -> list[dict]:
        """`picks` are post texts, or ids of posts in the index. Exploration posts come last, marked `explore`."""
        texts = [search_text(self.questions[p]) if p in self.questions else p for p in picks]
        ids = self.rank([self.search(self.both, t) for t in texts], skip=set(picks), k=k)
        feed = self.explore(ids, skip=set(picks))
        return [{**self.questions[i], "explore": i not in ids} for i in feed]


if __name__ == "__main__":
    if not sys.argv[1:]:
        sys.exit(__doc__)
    for q in Recommender().recommend(sys.argv[1:]):
        print(f"{q['site']:<12} {q['title']}{'  (something new)' if q['explore'] else ''}\n{'':<12} {q['url']} by {q['author']}")
