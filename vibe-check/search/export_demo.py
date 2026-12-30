"""Prepare the posts for the clickable demo in ../index.html.

    python export_demo.py

The quiz always offers the same posts, so the search for each one can be done ahead of time.
This runs the same search that evaluate.py tests, works out every feed the quiz can lead to,
and saves only the posts that can appear. The page then merges the results for a visitor's picks.
"""
import itertools
import json
import re
from pathlib import Path

from communities import TOPIC
from index import DATA
from recommend import EXPLORE, POPULARITY, Recommender, search_text

OUT = Path(__file__).parent.parent / "posts.js"
FEED = 10

# Each pair is two real posts from different topics. Together they cover all ten.
PAIRS = [
    ("diy-1928", "raspberrypi-86"),
    ("cooking-184", "fitness-40"),
    ("astronomy-12854", "boardgames-2468"),
    ("pets-120", "money-99235"),
    ("travel-37013", "scifi-1520"),
]
SHORT = 3  # people who came with a task get a shorter quiz

# Onboarding shouldn't open with these. The whole list was also read by a person (see SKIP).
SENSITIVE = re.compile(
    r"\b(die[ds]?|dying|death|dead|kill\w*|suicid\w*|murder\w*|cancer|disease|blood\w*|pregnan\w*|sex\w*|orgasm|gay|lesbian|"
    r"rac(e|ial|ist|ism)|religio\w*|muslim\w*|christian\w*|jew\w*|god|politic\w*|trump|nazi\w*|war|weapon\w*|gun\w*|drug\w*|marijuana|"
    r"alcohol|drunk|obes\w*|overweight|underweight|weight.loss|lose weight|fat|calori\w*|diet\w*|anorexi\w*|scam\w*|debt|bankrupt\w*|"
    r"divorce\w*|abus\w*|injur\w*|pain\w*|vomit\w*|poop\w*|urin\w*|pee\w*|euthan\w*|illness|sick\w*|trans|transgender|toilet\w*|\d+th grade|visa|immigra\w*|deport\w*|refugee\w*|naked|nude)\b",
    re.I,
)
SKIP = {
    "pets-11037", "pets-988", "pets-28533", "pets-33183", "pets-18409",
    "money-107513", "money-79065", "raspberrypi-40821", "travel-183503",
}


def allowed(q: dict) -> bool:
    return q["id"] not in SKIP and not SENSITIVE.search(f"{q['title']} {' '.join(q['tags']).replace('-', ' ')} {q['body'][:200]}")


def main():
    r = Recommender()
    qs = r.questions
    options = [q for pair in PAIRS for q in pair]
    found = {o: [q for q in r.search(r.both, search_text(qs[o])) if allowed(qs[q]) and q not in options] for o in options}
    popular = [q for q in r.by_popularity if allowed(qs[q]) and q not in options]
    popular = [next(q for q in popular if qs[q]["site"] == s) for s in dict.fromkeys(qs[q]["site"] for q in popular)]

    # Every way through the quiz: first, second, both or neither for each pair.
    r.by_popularity = popular
    shown, feeds = {*popular, *(q for o in options for q in r.rank([found[o]], set(), 10))}, {}
    for pairs in (PAIRS, PAIRS[:SHORT]):
        for answers in itertools.product(*[((a,), (b,), (a, b), ()) for a, b in pairs]):
            picks = tuple(p for answer in answers for p in answer)
            if picks and picks not in feeds:
                feeds[picks] = r.feed([found[p] for p in picks], set(picks), FEED)
                shown.update(feeds[picks])

    def post(qid):
        q = qs[qid]
        body = q["body"] if len(q["body"]) <= 150 else q["body"][:150].rsplit(" ", 1)[0].rstrip(",.;:") + "…"
        return {"site": q["site"], "topic": TOPIC[q["site"]], "title": q["title"], "body": body, "votes": q["score"], "url": q["url"], "author": q["author"], "authorUrl": q["author_url"]}

    # A post's rank in each search is all the page needs to merge them the same way.
    ranks = {o: {q: i for i, q in enumerate(found[o]) if q in shown} for o in options}
    data = {
        "pairs": PAIRS, "short": SHORT, "feed": FEED, "explore": EXPLORE, "popularity": POPULARITY,
        "popular": popular, "ranks": ranks, "posts": {q: post(q) for q in [*options, *sorted(shown)]},
    }
    OUT.write_text("// Made by search/export_demo.py. Posts are from Stack Exchange, licensed CC BY-SA.\nwindow.VIBE_POSTS = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    (DATA / "demo_feeds.json").write_text(json.dumps({",".join(k): v for k, v in feeds.items()}))
    print(f"{len(feeds):,} possible feeds, {len(shown)} posts, {OUT.stat().st_size / 1000:.0f} KB")


if __name__ == "__main__":
    main()
