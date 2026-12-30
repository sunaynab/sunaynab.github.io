"""Download the Stack Exchange archive (community release, data to 2026-03-31) and keep what the search and its test need.

    python fetch.py

Writes data/questions.jsonl (posts to search) and data/activity.jsonl (which questions each
account asked or answered, in time order). Raw archives are deleted after each community.
Content is CC BY-SA, so every question keeps its link and author.
"""
import html
import json
import random
import re
import shutil
import tempfile
import time
import urllib.request
from pathlib import Path
from xml.etree.ElementTree import iterparse

import py7zr

from communities import SITES

ARCHIVE = "https://huggingface.co/datasets/flymin/stackexchange_20260331/resolve/main"
DATA = Path(__file__).parent / "data"
MIN_SCORE = 5  # skip questions the community itself didn't find useful
MAX_PER_SITE = 6000  # keeps big communities from drowning out small ones


def plain(body: str, limit: int = 600) -> str:
    text = re.sub(r"<pre>.*?</pre>", " ", body, flags=re.S)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"


def download(url: str, path: Path, tries: int = 8):
    """The archive's mirrors drop connections, so pick up where the last try stopped."""
    for attempt in range(tries):
        have = path.stat().st_size if path.exists() else 0
        request = urllib.request.Request(url, headers={"Range": f"bytes={have}-"} if have else {})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                total = have * (response.status == 206) + int(response.headers["Content-Length"])
                with open(path, "ab" if response.status == 206 else "wb") as f:
                    shutil.copyfileobj(response, f, 1 << 20)
            if path.stat().st_size == total:
                return
        except OSError as error:
            print(f"  retrying {path.name}: {error}", flush=True)
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Could not download {url}")


def rows(path: Path):
    # Rows hang off the root element, so clear the root or a big file fills memory.
    events = iterparse(path, events=("start", "end"))
    _, root = next(events)
    for event, el in events:
        if event == "end" and el.tag == "row":
            yield el.attrib
            root.clear()


def tags(raw: str) -> list[str]:
    return [t for t in re.split(r"[<>|]+", raw or "") if t]


def read_site(site: str, folder: Path):
    account, name = {}, {}
    for r in rows(folder / "Users.xml"):
        if r.get("AccountId"):
            account[r["Id"]] = r["AccountId"]
        name[r["Id"]] = r.get("DisplayName", "")

    questions, acts = {}, []
    for r in rows(folder / "Posts.xml"):
        owner = r.get("OwnerUserId")
        if r["PostTypeId"] == "1":
            qid = f"{site}-{r['Id']}"
            if int(r["Score"]) >= MIN_SCORE and "ClosedDate" not in r:
                questions[qid] = {
                    "id": qid, "site": site, "title": r["Title"], "body": plain(r["Body"]),
                    "tags": tags(r.get("Tags")), "score": int(r["Score"]), "date": r["CreationDate"][:10],
                    "url": f"https://{site}.stackexchange.com/q/{r['Id']}",
                    "author": name.get(owner, r.get("OwnerDisplayName", "")),
                    "author_url": f"https://{site}.stackexchange.com/users/{owner}" if owner else "",
                }
        elif r["PostTypeId"] == "2":
            qid = f"{site}-{r['ParentId']}"
        else:
            continue
        if owner in account:
            acts.append((account[owner], qid, r["CreationDate"]))
    if len(questions) > MAX_PER_SITE:
        keep = random.Random(site).sample(sorted(questions), MAX_PER_SITE)
        questions = {q: questions[q] for q in keep}
    return questions, [a for a in acts if a[1] in questions]


def main():
    DATA.mkdir(exist_ok=True)
    activity: dict[str, list] = {}
    with open(DATA / "questions.jsonl", "w") as out:
        for site in SITES:
            with tempfile.TemporaryDirectory(dir=DATA) as tmp:
                archive = Path(tmp) / "site.7z"
                download(f"{ARCHIVE}/{site}.stackexchange.com.7z", archive)
                with py7zr.SevenZipFile(archive) as z:
                    z.extract(path=tmp, targets=["Posts.xml", "Users.xml"])
                questions, acts = read_site(site, Path(tmp))
            for q in questions.values():
                out.write(json.dumps(q, ensure_ascii=False) + "\n")
            for account, qid, when in acts:
                activity.setdefault(account, []).append((when, qid))
            print(f"{site}: {len(questions):,} questions, {len(acts):,} asks and answers", flush=True)

    # Account ids are replaced with plain numbers. The test only needs to know which actions go together.
    with open(DATA / "activity.jsonl", "w") as out:
        n = 0
        for acts in activity.values():
            seen = list(dict.fromkeys(q for _, q in sorted(acts)))
            if len(seen) >= 8:
                out.write(json.dumps({"person": n, "questions": seen}) + "\n")
                n += 1
    print(f"{n:,} people with at least 8 questions")


if __name__ == "__main__":
    main()
