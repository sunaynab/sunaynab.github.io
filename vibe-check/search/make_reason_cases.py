"""Prepare the posts that need a "why this post" reason in the quiz demo.

    python make_reason_cases.py
"""
import json
from pathlib import Path

from index import load_questions

HERE = Path(__file__).parent


def main():
    demo = json.loads((HERE.parent / "posts.js").read_text().split("window.VIBE_POSTS = ")[1].rstrip(";\n"))
    questions = load_questions()
    cases = [
        {"pick_id": pick, "pick": questions[pick]["title"], "posts": [{k: questions[q][k] for k in ("id", "title", "body")} for q in sorted(ranks, key=ranks.get)]}
        for pick, ranks in demo["ranks"].items()
    ]
    (HERE / "reason-cases.json").write_text(json.dumps(cases, ensure_ascii=False, indent=1))
    print(sum(len(c["posts"]) for c in cases), "reasons to write for", len(cases), "picks")


if __name__ == "__main__":
    main()
