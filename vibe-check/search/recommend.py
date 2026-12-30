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

    def include_every_pick(self, feed: list[str], rankings: list[list[str]], skip: set[str], popularity: float = POPULARITY) -> list[str]:
        """If a pick led to nothing in the feed, give it the last spot that can be spared."""
        feed, lists = list(feed), [set(r) for r in rankings]
        for ranking in rankings:
            best = self.rank([ranking], skip, 1, popularity)
            if not best or any(q in ranking for q in feed):
                continue
            for i in reversed(range(len(feed))):
                rest = feed[:i] + feed[i + 1 :]
                # Don't take the only post another pick has.
                if all(any(q in found for q in rest) for found in lists if feed[i] in found):
                    feed = [*rest, *best]
                    break
        return feed

    def explore(self, matched: list[str], skip: set[str], slots: int = EXPLORE) -> list[str]:
        """Add well-liked posts from communities the feed doesn't have yet."""
        seen = {self.questions[q]["site"] for q in [*matched, *skip] if q in self.questions}
        fresh: list[str] = []
        for q in self.by_popularity:
            if len(fresh) == slots:
                break
            if self.questions[q]["site"] not in seen:
                fresh.append(q)
                seen.add(self.questions[q]["site"])
        return matched + fresh

    def feed(self, rankings: list[list[str]], picks: set[str], k: int = 10, popularity: float = POPULARITY, explore: int = EXPLORE) -> list[str]:
        """The whole recipe: best matches, something for every pick, then a few posts from outside them."""
        matched = self.rank(rankings, picks, k - explore, popularity)
        matched = self.include_every_pick(matched, rankings, picks, popularity)
        return self.explore(matched, picks, explore)

    def recommend(self, picks: list[str], k: int = 10) -> list[dict]:
        """`picks` are post texts, or ids of posts in the index. Exploration posts come last, marked `explore`."""
        texts = [search_text(self.questions[p]) if p in self.questions else p for p in picks]
        rankings = [self.search(self.both, t) for t in texts]
        matched = {q for ranking in rankings for q in ranking}
        return [{**self.questions[i], "explore": i not in matched} for i in self.feed(rankings, set(picks), k)]


if __name__ == "__main__":
    if not sys.argv[1:]:
        sys.exit(__doc__)
    for q in Recommender().recommend(sys.argv[1:]):
        print(f"{q['site']:<12} {q['title']}{'  (something new)' if q['explore'] else ''}\n{'':<12} {q['url']} by {q['author']}")
