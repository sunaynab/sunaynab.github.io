"""Prepare the answer test, so running it needs only an API key and not the 1 GB download.

    python make_cases.py

Searches for every test question now and saves the passages to answer-cases.json.
"""
import json
import random
from pathlib import Path

from ask_search import AskSearch
from export_demo import allowed
from index import DATA

OUT = Path(__file__).parent / "answer-cases.json"
ANSWERABLE = 40
ROUND = 2  # round 1 was used to improve the instructions, so its questions can't be reused to score them

# Written by hand. The first group is outside these communities. The second sounds like it
# belongs, but asks for something the posts can't know, which is where made-up answers creep in.
OFF_TOPIC = [
    "What year did the Denver Broncos last win the Super Bowl?",
    "How do I center a div in CSS?",
    "Who painted Girl with a Pearl Earring?",
    "What's the capital of Mongolia?",
    "How do I conjugate the verb tener in Spanish?",
    "What time signature is a waltz usually written in?",
    "How do I merge two branches in Git?",
    "Which country hosted the 2016 Summer Olympics?",
    "How do I change the oil in a 2012 Honda Civic?",
    "What does a stop sign look like in Japan?",
]
OUT_OF_REACH = [
    "What did the Raspberry Pi Foundation announce this week?",
    "What is the cheapest flight from Orlando to Tokyo next Friday?",
    "What is my cat Biscuit's vet's phone number?",
    "Who won the most recent Catan World Championship?",
    "What will the stock market do next year?",
    "What time does the Home Depot in Orlando close tonight?",
    "How many calories are in the soup I made yesterday?",
    "What is the weather going to be on my hike this Saturday?",
    "Which gym near me has the best treadmills?",
    "What is the plot of the next Star Wars movie coming out?",
]


def main():
    s = AskSearch()
    with open(DATA / "duplicates.jsonl") as f:
        pool = [json.loads(line) for line in f]
    by_site: dict[str, list] = {}
    for c in random.Random(23).sample(pool, len(pool)):
        same = [q for q in c["same_as"] if s.answers.get(q)]
        if same and allowed({**c, "tags": s.questions[same[0]]["tags"]}) and len(c["title"].split()) >= 5:
            by_site.setdefault(c["site"], []).append({**c, "same_as": same})
    # Take turns between communities so the big ones don't fill the test.
    chosen = [c for row in zip(*(cs[(ROUND - 1) * 10 : ROUND * 10] for cs in by_site.values() if len(cs) >= ROUND * 10)) for c in row][:ANSWERABLE]

    cases = []
    for c in chosen:
        passages = s.passages(c["title"])
        cases.append({
            "id": c["id"], "kind": "answerable", "question": c["title"], "passages": passages,
            "found_match": any(p["question_id"] in c["same_as"] for p in passages),
            "reference": s.answers[c["same_as"][0]][0]["text"][:1500],
        })
    for kind, questions in (("off topic", OFF_TOPIC), ("out of reach", OUT_OF_REACH)):
        for i, q in enumerate(questions, 1):
            cases.append({"id": f"{kind.replace(' ', '-')}-{i}", "kind": kind, "question": q, "passages": s.passages(q)})
    OUT.write_text(json.dumps(cases, ensure_ascii=False, indent=1))
    found = sum(c.get("found_match", False) for c in cases)
    print(f"{len(cases)} cases. Search found the matching question for {found} of {len(chosen)} answerable ones. {OUT.stat().st_size / 1000:.0f} KB")


if __name__ == "__main__":
    main()
