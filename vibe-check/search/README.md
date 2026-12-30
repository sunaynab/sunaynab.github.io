# Vibe Check search (RAG with LlamaIndex)

The [prototype](../README.md) ranks a handful of made-up posts by points. This version takes the same kind of quiz picks and searches 58,360 real posts, then explains each match using only what the post says.

1. **Retrieve.** Each pick is searched two ways: by meaning (vectors) and by keyword (BM25). LlamaIndex merges the two lists, then the lists for each pick are merged into one feed.
2. **Explore.** Two of the ten slots go to well-liked posts from communities outside the picks.
3. **Generate.** An LLM says why each match fits. It must quote the post, and the code checks that the quote is really there. If not, the reason is replaced with a plain one.

## Does it work?

Tested on 2,214 real people. Their first 4 questions stand in for quiz picks, and each 10-post feed is scored against what they went on to ask or answer. Full table and error ranges: [results.md](results.md).

| Feed | Same topic as something they did later | Contains a question they went on to ask or answer | Shows a community they later joined |
|---|---|---|---|
| Most popular overall | 7% | 1.5% | 40% |
| Popular posts in the picked communities (like the prototype) | 42% | 8.2% | 0% |
| Search by both | **57%** | **17.2%** | 11% |
| Search by both, with 2 exploration slots | 47% | 15.0% | **40%** |

**What I take from it**

- Search is clearly better than popular lists at finding what someone cares about next.
- Combining meaning and keywords was only slightly better than either alone.
- Pure matching rarely shows people something new. Two exploration slots fix that, at the cost of 10 points of topic match. That's a product decision, so it's a setting (`EXPLORE` in `recommend.py`).

**What it doesn't show**

- These are people who ask and answer questions, which isn't the same as people scrolling a feed.
- It looks at past behavior. Whether a better first feed brings people back on day 7 still needs a live test.
- The first 4 questions are a stand-in for the quiz, which shows everyone the same pairs.
- The written explanations haven't been graded yet.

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

export ANTHROPIC_API_KEY=...   # only for the explanations
python explain.py "Hand-cut dovetails, attempt number 14"
```

## Data

Posts come from the [Stack Exchange data dump](https://huggingface.co/datasets/flymin/stackexchange_20260331) (community release, data to March 31, 2026), licensed [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/). Every post keeps its link and author. The data isn't stored in this repo. The test uses only which questions the same account asked or answered, with account ids replaced by plain numbers.
