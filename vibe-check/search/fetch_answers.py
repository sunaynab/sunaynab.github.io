"""Get what the Ask feature needs, for the questions fetch.py already saved.

    python fetch_answers.py

Writes data/answers.jsonl (the best two answers to each question) and data/duplicates.jsonl
(questions that Stack Exchange users marked as duplicates of one in the index). The second file
is a ready-made search test: the same question in different words, with the right match known.
"""
import json
import tempfile
from collections import defaultdict
from pathlib import Path

import py7zr

from communities import SITES
from fetch import ARCHIVE, DATA, download, plain, rows

PER_QUESTION = 2
MAX_ANSWER = 4000  # characters; long answers are split into passages later


def read_site(site: str, folder: Path, wanted: set[str]):
    name = {r["Id"]: r.get("DisplayName", "") for r in rows(folder / "Users.xml")}
    duplicate_of = {}
    for r in rows(folder / "PostLinks.xml"):
        if r["LinkTypeId"] == "3" and f"{site}-{r['RelatedPostId']}" in wanted:
            duplicate_of.setdefault(r["PostId"], set()).add(f"{site}-{r['RelatedPostId']}")

    answers, accepted, duplicates = defaultdict(list), {}, []
    for r in rows(folder / "Posts.xml"):
        if r["PostTypeId"] == "1":
            qid = f"{site}-{r['Id']}"
            accepted[qid] = r.get("AcceptedAnswerId")
            if r["Id"] in duplicate_of and qid not in wanted:
                duplicates.append({"id": qid, "site": site, "title": r["Title"], "body": plain(r["Body"], 400), "same_as": sorted(duplicate_of[r["Id"]])})
        elif r["PostTypeId"] == "2" and int(r["Score"]) >= 1 and f"{site}-{r['ParentId']}" in wanted:
            owner = r.get("OwnerUserId")
            answers[f"{site}-{r['ParentId']}"].append({
                "id": f"{site}-a{r['Id']}", "question": f"{site}-{r['ParentId']}", "score": int(r["Score"]),
                "text": plain(r["Body"], MAX_ANSWER), "url": f"https://{site}.stackexchange.com/a/{r['Id']}",
                "author": name.get(owner, r.get("OwnerDisplayName", "")),
                "author_url": f"https://{site}.stackexchange.com/users/{owner}" if owner else "",
            })
    best = []
    for qid, found in answers.items():
        for a in found:
            a["accepted"] = a["id"] == f"{site}-a{accepted.get(qid)}"
        best += sorted(found, key=lambda a: (-a["score"], not a["accepted"]))[:PER_QUESTION]
    return best, duplicates


def main():
    wanted = defaultdict(set)
    with open(DATA / "questions.jsonl") as f:
        for q in map(json.loads, f):
            wanted[q["site"]].add(q["id"])
    with open(DATA / "answers.jsonl", "w") as out, open(DATA / "duplicates.jsonl", "w") as dup:
        for site in SITES:
            with tempfile.TemporaryDirectory(dir=DATA) as tmp:
                archive = Path(tmp) / "site.7z"
                download(f"{ARCHIVE}/{site}.stackexchange.com.7z", archive)
                with py7zr.SevenZipFile(archive) as z:
                    z.extract(path=tmp, targets=["Posts.xml", "Users.xml", "PostLinks.xml"])
                answers, duplicates = read_site(site, Path(tmp), wanted[site])
            for a in answers:
                out.write(json.dumps(a, ensure_ascii=False) + "\n")
            for d in duplicates:
                dup.write(json.dumps(d, ensure_ascii=False) + "\n")
            print(f"{site}: {len(answers):,} answers, {len(duplicates):,} duplicate questions", flush=True)


if __name__ == "__main__":
    main()
