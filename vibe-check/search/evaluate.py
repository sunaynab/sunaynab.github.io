"""Does search beat "most popular" for a new user? Test it on what real people went on to do.

    python evaluate.py

Each person's first 4 questions stand in for their quiz picks. The feed is scored against the
questions they asked or answered afterwards. Settings are chosen on a tuning group, and the
numbers reported come from a separate group of people.
"""
import itertools
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from index import DATA, load_questions, search_text
from recommend import Recommender

PICKS, K = 4, 10
OUT = Path(__file__).parent / "results.md"


def score(feed: list[str], later: set[str], picks: list[str], questions: dict) -> dict:
    sites = {questions[q]["site"] for q in later}
    new_sites = sites - {questions[q]["site"] for q in picks}
    tags = {(questions[q]["site"], t) for q in later for t in questions[q]["tags"]}
    # How many picks have at least one post from their own community in the feed.
    fed = {questions[q]["site"] for q in feed}
    result = {
        "covered": mean(questions[p]["site"] in fed for p in picks),
        "exact": float(any(q in later for q in feed)),
        "topic": mean(any((questions[q]["site"], t) in tags for t in questions[q]["tags"]) for q in feed),
        "community": mean(questions[q]["site"] in sites for q in feed),
    }
    if new_sites:
        result["discovery"] = float(any(questions[q]["site"] in new_sites for q in feed))
    return result


def average(rows: list[dict]) -> dict:
    return {m: mean(r[m] for r in rows if m in r) for m in ("exact", "topic", "community", "discovery", "covered")}


def margin(rows_a: list[dict], rows_b: list[dict], metric: str, rounds: int = 2000) -> tuple[float, float]:
    """95% range for the average difference between two methods on the same people (bootstrap)."""
    diff = np.array([a[metric] - b[metric] for a, b in zip(rows_a, rows_b) if metric in a])
    rng = np.random.default_rng(0)
    means = [diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(rounds)]
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def main():
    r = Recommender()
    questions = r.questions
    with open(DATA / "activity.jsonl") as f:
        people = [json.loads(line)["questions"] for line in f]
    random.Random(7).shuffle(people)
    tuning, testing = people[: len(people) // 3], people[len(people) // 3 :]

    # Search once per picked question, reusing the vectors made when the index was built.
    order = {q: i for i, q in enumerate(questions)}
    vectors = np.vstack([np.load(p) for p in sorted((DATA / "vectors").glob("*.npy"))])
    found: dict[str, dict] = {"meaning": {}, "keyword": {}, "both": {}}
    wanted = {q for p in people for q in p[:PICKS]}
    for n, q in enumerate(wanted):
        text, vector = search_text(questions[q]), vectors[order[q]].tolist()
        for name in found:
            found[name][q] = r.search(getattr(r, name), text, vector)
        if n % 2000 == 0:
            print(f"searched {n:,}/{len(wanted):,}", flush=True)

    ranked = sorted(questions, key=lambda q: -questions[q]["score"])
    by_site = defaultdict(list)
    for q in ranked:
        by_site[questions[q]["site"]].append(q)

    def popular(picks):
        return [q for q in ranked[: K + PICKS] if q not in picks][:K]

    def topic_popular(picks):
        """Close to what the prototype does: popular posts from the communities you picked."""
        sites = [questions[p]["site"] for p in picks]
        lists = {s: iter(q for q in by_site[s] if q not in picks) for s in sites}
        return [next(lists[sites[i % len(sites)]]) for i in range(K)]

    def search(name, popularity):
        return lambda picks: r.rank([found[name][p] for p in picks], set(picks), K, popularity)

    def take_turns(picks):
        """Strictly fair alternative: each pick adds its next best post in turn."""
        queues, feed = [r.rank([found["both"][p]], set(picks), 50, best["both"]) for p in picks], []
        for post in (q for row in itertools.zip_longest(*queues) for q in row if q):
            if post not in feed:
                feed.append(post)
        return feed[:K]

    def feed(explore):
        return lambda picks: r.feed([found["both"][p] for p in picks], set(picks), K, best["both"], explore)

    def run(method, group):
        return [score(method(p[:PICKS]), set(p[PICKS:]), p[:PICKS], questions) for p in group]

    weights = (0, 0.05, 0.1, 0.2, 0.4, 0.8)
    best, lines = {}, []
    for name in found:
        tried = {w: average(run(search(name, w), tuning)) for w in weights}
        best[name] = max(weights, key=lambda w: tried[w]["topic"])
        print(name, {w: {m: round(v, 3) for m, v in t.items()} for w, t in tried.items()}, "->", best[name])

    methods = {
        "Most popular overall": popular,
        "Popular in picked communities (like the prototype)": topic_popular,
        "Search by keyword": search("keyword", best["keyword"]),
        "Search by meaning": search("meaning", best["meaning"]),
        "Search by both": search("both", best["both"]),
    }
    methods["Search by both, strict turns"] = take_turns
    methods["Search by both, something for every pick"] = feed(0)
    methods["Search by both, something for every pick, 2 exploration slots"] = feed(2)
    rows = {name: run(method, testing) for name, method in methods.items()}
    lines += [
        "# Does search beat a popular list?", "",
        f"{len(testing):,} people, {len(questions):,} questions, first {PICKS} questions as picks, a feed of {K}.", "",
        "| Feed | Same topic as something they did later | Same community | Contains a question they went on to ask or answer | Shows a community they later joined | Picks with a post in the feed |",
        "|---|---|---|---|---|---|",
    ]
    for name, rs in rows.items():
        a = average(rs)
        lines.append(f"| {name} | {a['topic']:.0%} | {a['community']:.0%} | {a['exact']:.1%} | {a['discovery']:.0%} | {a['covered']:.0%} |")
    base = rows["Popular in picked communities (like the prototype)"]
    lines += ["", "Difference from popular posts in the picked communities, with a 95% range:", ""]
    for name in list(methods)[2:]:
        parts = []
        for metric, label in (("topic", "same topic"), ("exact", "exact question"), ("discovery", "new community")):
            lo, hi = margin(rows[name], base, metric)
            parts.append(f"{label} {lo * 100:+.1f} to {hi * 100:+.1f} points")
        lines.append(f"- {name}: " + ", ".join(parts))
    lines += ["", f"The 'later joined' column covers the {sum('discovery' in x for x in base):,} people who later joined a community outside their picks. "
              f"Popularity weights, chosen on a separate {len(tuning):,} people: " + ", ".join(f"{k} {v}" for k, v in best.items()) + "."]
    mixed = [i for i, p in enumerate(testing) if len({questions[q]["site"] for q in p[:PICKS]}) >= 3]
    lines += ["", f"## People with mixed picks", "", f"The {len(mixed):,} people whose picks span three or more communities, which is closest to the quiz.", "",
              "| Feed | Same topic | Contains a question they went on to ask or answer | Picks with a post in the feed |", "|---|---|---|---|"]
    for name, rs in rows.items():
        a = average([rs[i] for i in mixed])
        lines.append(f"| {name} | {a['topic']:.0%} | {a['exact']:.1%} | {a['covered']:.0%} |")
    for name in ("Search by both, something for every pick",):
        lo, hi = margin([rows[name][i] for i in mixed], [rows["Search by both"][i] for i in mixed], "topic")
        lines += ["", f"Something for every pick, against plain merging, same topic: {lo * 100:+.1f} to {hi * 100:+.1f} points (95% range)."]
    OUT.write_text("\n".join(lines) + "\n")
    print("\n" + OUT.read_text())


if __name__ == "__main__":
    main()
