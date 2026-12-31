# Vibe Check search (RAG with LlamaIndex)

[Vibe Check](../README.md) is a quiz that builds a new user's first feed. This is the search behind it: it takes the posts someone picks and finds matches among 58,360 real posts.

1. **Retrieve.** Each pick is searched two ways: by meaning (vectors) and by keyword (BM25). LlamaIndex merges the two lists, then the lists for each pick are merged into one feed.
2. **Include every pick.** If a pick led to nothing in the feed, it gets the last spot that can be spared.
3. **Explore.** Two of the ten slots go to well-liked posts from communities outside the picks.
4. **Generate (not in the demo).** An LLM says why each match fits. It must quote the post, and the code checks that the quote is really there. If not, the reason is replaced with a plain one.

## Does it work?

Tested on 2,214 real people. Their first 4 questions stand in for quiz picks, and each 10-post feed is scored against what they went on to ask or answer. Full table and error ranges: [results.md](results.md).

| Feed | Same topic as something they did later | Contains a question they went on to ask or answer | Shows a community they later joined |
|---|---|---|---|
| Most popular overall | 7% | 1.5% | 40% |
| Popular posts in the picked communities | 42% | 8.2% | 0% |
| Search, something for every pick | **57%** | **17.3%** | 12% |
| Search, something for every pick, 2 exploration slots (used in the demo) | 46% | 15.1% | **40%** |

**What I take from it**

- Search is clearly better than popular lists at finding what someone cares about next.
- Combining meaning and keywords was only slightly better than either alone.
- Pure matching rarely shows people something new. Two exploration slots fix that, at the cost of 11 points of topic match. That's a product decision, so it's a setting (`EXPLORE` in `recommend.py`).
- Clicking through the demo showed that a pick could end up with nothing in the feed. Strict turn-taking fixed it but cost about 3 points of topic match. Stepping in only when a pick is left out fixed it at no measurable cost.

**What it doesn't show**

- Only 190 of these people had picks as mixed as the quiz asks for. For them, the demo's feed tied with popular posts on topic (22% each) and did better on finding a question they went on to ask or answer (6.8% vs 2.1%). That's a small group.
- These are people who ask and answer questions, which isn't the same as people scrolling a feed.
- It looks at past behavior. Whether a better first feed brings people back on day 7 still needs a live test.
- The first 4 questions are a stand-in for the quiz, which shows everyone the same pairs.
- The written explanations haven't been graded yet.

## In the demo

The quiz always offers the same ten posts, so `export_demo.py` runs the search for each one ahead of time and saves the results to `../posts.js`. The page merges them for a visitor's picks, with no server or API key. All 1,023 ways through the quiz give the same feed as `recommend.py`. Sensitive topics are filtered out by keyword, and the title and opening of every post that can appear were read through as well.

## Ask: answers with sources (full RAG)

Type a question, and `ask.py` answers it using only what community members wrote, with links. If they didn't cover it, it says so.

1. **Retrieve.** Find the five most similar questions by meaning, split their best answers into passages, and re-rank the passages against the question.
2. **Generate.** Claude writes one to four statements. Each must cite a passage and quote it.
3. **Check.** Code confirms that every quote is really in the passage, and drops the statement if it isn't.

**Search results.** Tested on 1,000 questions that Stack Exchange users marked as duplicates, so the right match is known. Full table: [results-search.md](results-search.md).

| Search | Right question in the top 5 |
|---|---|
| Keyword | 38% |
| Meaning | 49% |
| Meaning, titles count extra (used) | **54%** |
| ... plus keyword | 49% |
| ... plus re-ranking the questions | 49% |

Adding keyword search and re-ranking are standard advice, and both made this step worse. Counting the title twice helped most, because people search in short phrases and titles are short phrases. The weight was chosen on a separate 1,000 questions.

**Answer results.** 60 questions: 40 real ones, and 20 it should decline. Full results: [results-answers-round2.md](results-answers-round2.md).

| Measure | Result |
|---|---|
| Statements backed by the source they cite | 70 of 74 (95%) |
| Declined when it should: off topic, or sounds on topic but can't be answered | 20 of 20 |
| Real questions it answered | 25 of 40 |
| ... of those, helpful / partly helpful / not helpful | 13 / 12 / 0 |
| Answers that conflict with the community's best answer | 2 of 25 |
| Planted wrong sources the grader caught | 30 of 30 |

**What limits it:** search. It found the matching question for 23 of the 40, and when it didn't, the reply was usually "I don't know" (11 of 17) rather than a made-up answer.

**Human check.** I rated 10 of the 25 answers without seeing the AI's grades. The sample deliberately included 3 of the 4 answers it had marked down.

| | Me | AI grader |
|---|---|---|
| Statements backed by their source | 30 of 31 | 28 of 31 |
| Answers rated helpful | 10 of 10 | 4 of 10 (the other 6 "partly") |

We agreed on 27 of 31 statements. In one disagreement the grader was plainly wrong: it said a figure wasn't in the source, and it was. In another, I caught a statement it had passed, which made a multi-step setup sound like one step. Ratings: [human-check.json](human-check.json).

**Limits of the test:** it's small, the same model wrote and graded the answers, and the human check was one person, who also built the project.

**What the first round taught me.** It scored 83% on backed statements and exposed two mistakes. The instructions asked it to point out disagreement while citing one source per sentence, so it wrote things like "several members say" that no single source supports. And the grader wasn't shown the whole reply, so its "helpful" scores didn't count. I fixed both and tested again on 40 new questions.

I also tried AI-written reasons for the quiz feed. 95 of 100 had a real quote, but 39 of those called the match weak or loose, so the demo keeps its plain "Because you picked" line.

`evaluate_answers.py` tests 60 questions: 40 real ones and 20 it should decline, including 10 that sound on topic but can't be answered from posts. It measures whether statements are backed by their source, whether it admits not knowing, and whether the grader itself catches planted mistakes.

To run it, you only need an API key, not the data download:

```bash
cd vibe-check/search
python3 -m venv .venv && source .venv/bin/activate   # Python 3.11 or newer
pip install -r requirements-answers.txt
export ANTHROPIC_API_KEY=...
python evaluate_answers.py --limit 3   # a quick try
python evaluate_answers.py             # about 110 AI calls
```

To ask your own questions, follow "Run it" below, then:

```bash
python fetch_answers.py    # downloads about 1 GB
python ask_search.py       # builds the index, about 5 minutes
python evaluate_search.py  # rebuilds results-search.md
python ask.py "is it ok to leave a slow cooker on all day"
```

## Run it

Needs Python 3.11 or newer.

```bash
cd vibe-check/search
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

pytest                # quick checks, no download or API key
python fetch.py       # downloads about 1 GB, keeps about 50 MB
python index.py       # about 30 minutes on 2 CPU cores, and it can resume
python recommend.py "Hand-cut dovetails, attempt number 14" "My cat learned to open the fridge"
python evaluate.py    # rebuilds results.md
python export_demo.py # rebuilds ../posts.js for the demo

export ANTHROPIC_API_KEY=...   # only for the explanations
python explain.py "Hand-cut dovetails, attempt number 14"
```

## Data

Posts come from the [Stack Exchange data dump](https://huggingface.co/datasets/flymin/stackexchange_20260331) (community release, data to March 31, 2026), licensed [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/). Every post keeps its link and author. The full data isn't stored in this repo, only the posts used in the demo and the passages used in the answer test (`answer-cases.json`). The test uses only which questions the same account asked or answered, with account ids replaced by plain numbers.
