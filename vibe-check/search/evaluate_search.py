"""How often does Ask find the right question when it's worded differently?

    python evaluate_search.py

Uses questions that Stack Exchange users marked as duplicates. The duplicate's title is the
search, and the question it points to is the right answer. Duplicates aren't in the index.
The extra weight on titles was chosen on a different 1,000 duplicates.
"""
import json
import random
import time
from pathlib import Path
from statistics import mean

import numpy as np

from ask_search import AskSearch
from index import DATA
from recommend import merge

OUT = Path(__file__).parent / "results-search.md"
CASES = 1000


def measure(found: list[str], right: set[str]) -> dict:
    rank = next((i for i, q in enumerate(found[:10]) if q in right), None)
    return {"first": rank == 0, "top3": rank is not None and rank < 3, "top5": rank is not None and rank < 5, "mrr": 1 / (rank + 1) if rank is not None else 0}


def main():
    s = AskSearch()
    with open(DATA / "duplicates.jsonl") as f:
        cases = [json.loads(line) for line in f]
    # Leave out duplicates with the same title, which would be too easy.
    cases = [c for c in cases if c["title"].lower().strip("? ") not in {s.questions[q]["title"].lower().strip("? ") for q in c["same_as"]}]
    cases = random.Random(11).sample(cases, CASES)

    def with_keywords(q):
        scores = merge([s.search(s.titled, q), s.search(s.keyword, q)])
        return sorted(scores, key=scores.get, reverse=True)

    def reranked(q):
        ids = s.similar_questions(q, k=20)
        return [ids[i] for i, _ in s.rerank(q, [f"{s.questions[x]['title']}. {s.questions[x]['body'][:200]}" for x in ids])]

    methods = {
        "Keyword": lambda q: s.search(s.keyword, q),
        "Meaning": lambda q: s.search(s.meaning, q),
        "Meaning, titles count extra (used)": lambda q: s.search(s.titled, q),
        "... plus keyword": with_keywords,
        "... plus re-ranking": reranked,
    }
    rows, seconds = {}, {}
    for name, find in methods.items():
        start = time.time()
        rows[name] = [measure(find(c["title"]), set(c["same_as"])) for c in cases]
        seconds[name] = (time.time() - start) / len(cases)
        print(name, {m: round(mean(r[m] for r in rows[name]), 3) for m in rows[name][0]}, f"{seconds[name]:.2f}s", flush=True)

    lines = ["# Does Ask find the right question?", "",
             f"{len(cases):,} questions that Stack Exchange users marked as duplicates, searched against {len(s.questions):,}. A hit means finding the question they were matched to.", "",
             "| Search | Right one first | In the top 3 | In the top 5 | Average 1/rank | Time per search |", "|---|---|---|---|---|---|"]
    for name, rs in rows.items():
        a = {m: mean(r[m] for r in rs) for m in rs[0]}
        lines.append(f"| {name} | {a['first']:.0%} | {a['top3']:.0%} | {a['top5']:.0%} | {a['mrr']:.2f} | {seconds[name]:.2f}s |")
    rng = np.random.default_rng(0)
    lines += ["", "Difference in top 5 (95% range):", ""]
    used = "Meaning, titles count extra (used)"
    for a, b in ((used, "Meaning"), ("... plus keyword", used), ("... plus re-ranking", used)):
        diff = np.array([int(x["top5"]) - int(y["top5"]) for x, y in zip(rows[a], rows[b])])
        boot = [diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(2000)]
        lines.append(f"- {a.replace(" (used)", "")} vs. {b.replace(" (used)", "").lower()}: {np.percentile(boot, 2.5) * 100:+.1f} to {np.percentile(boot, 97.5) * 100:+.1f} points")
    OUT.write_text("\n".join(lines) + "\n")
    print("\n" + OUT.read_text())


if __name__ == "__main__":
    main()
