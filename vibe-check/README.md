# Vibe Check: onboarding that solves cold start

**A 60-second "this or that" quiz that gives a new user a feed worth coming back to.**

### [▶ Try the live prototype](https://sunaynabhikha.com/vibe-check/)

![Vibe Check walkthrough](assets/vibe-check-demo.gif)

> A product concept for community and content apps, shown in a fictional app. The posts are real questions from Stack Exchange, used under CC BY-SA. The four jokes are made up. Not affiliated with Stack Exchange.

## Built with

| | |
|---|---|
| **RAG** | LlamaIndex, Claude, embeddings (BGE), FAISS vector search, cross-encoder re-ranking, checked citations |
| **Recommendations** | Hybrid search (vectors + BM25 keywords), rank fusion, exploration slots |
| **Languages** | Python for search and testing, JavaScript for the quiz |
| **Skills it covers** | Cold start, search quality, RAG evaluation, AI-graded tests with a human check, responsible defaults, product design |

**The RAG feature, Ask,** answers questions using only what community posts say, with sources. In a 60-question test, 95% of its statements were backed by the source they cited, and it declined all 20 questions it couldn't answer. It's a command-line tool with [saved examples on my site](https://sunaynabhikha.com/vibe-check.html). [How it works, results and limits](search/README.md#ask-answers-with-sources-full-rag).

---

## The problem

Every personalized product has the same awkward first minute. The app knows nothing about the new user, so it shows them what's popular. That's the least personal thing it has.

The usual fix is a topic picker. It's quick, but it falls short:

- **Labels are vague.** "Gaming" or "Science" can each cover thousands of communities or creators with very different tones.
- **It misses the voice.** People stay for humor, honesty and depth. A topic grid shows none of that.
- **It ignores intent.** Someone researching a purchase needs something different from someone looking to unwind.
- **There's no payoff.** Picking topics feels like filling in a form.

## The solution

Vibe Check replaces the topic picker with a short game. Every answer teaches the recommender something, and every screen shows the user what the product feels like.

| Step | What the user does | What the recommender learns |
| --- | --- | --- |
| 1. Intent | Says what brought them here | Whether to use a shorter, focused path |
| 2. This or that | Picks which of two posts they'd open first (3 or 5 rounds), then which pick is most them | What they like, and what they don't |
| 3. Humor | Picks the post that made them laugh | Tone: wholesome, chaotic, nerdy or deadpan |
| 4. Result | Gets a persona and a starter pack of communities | One-tap joins, the strongest signal of all |
| 5. First feed | Sees real posts matched to their picks, plus two from outside them, with first-week quests | Likes, saves and full reads |

### Design principles

1. **Every answer is a post.** Each pick is matched to other posts, not to an abstract label.
2. **Intent before interests.** Why someone came changes what they need first.
3. **Voice, not just topics.** A humor round sets the tone of the result.
4. **Short and skippable.** Skipping still gives a reasonable default feed.
5. **A payoff worth finishing.** A fun persona and a ready-made starter pack.

## Where this could apply

The pattern fits any product that has to personalize before it has data:

- **Communities and social:** which groups or people to follow first
- **Streaming and media:** which shows, podcasts or creators to surface first
- **Learning and work tools:** which courses, content or people to suggest first

## What the prototype does

- Full clickable flow, from the welcome screen to a personalized feed
- A shorter quiz for people who came with a specific job to do
- "Both" and "Neither" options, so weak preferences still count
- Starter pack with one-tap join and unjoin
- A feed of real posts that says why each one is there
- Two posts from outside the picks, so early answers don't lock users in
- First-week quests for joining, liking, saving and reading
- Opt-in sharing that shares only the persona, never the username or communities
- A skip path that falls back to a popular feed

## Planned

- A panel that shows interest weights updating after each tap
- Seeding the first round from the page a new user arrived on
- Choosing each pair by which question would teach the model most

## Does the matching work?

The feed comes from a search over 58,360 real posts, built with LlamaIndex. I tested it on the past activity of 2,214 people: 57% of its posts were on a topic they came back to, against 42% for popular posts from the same communities. With two spots saved for something new, that is 46%, but of the people who later joined a new community, 40% would have seen one, up from 12%.

How it works, full results and limits: [`search/`](search/README.md).

## How I'd measure success

The goal is retention, not quiz completion. A fun quiz that leads to a bad feed is a failure.

| Type | Metric |
| --- | --- |
| North star | Day-7 retention of new users |
| Leading indicator | Communities joined in the first session |
| Input | Time to first meaningful action |
| Input | Quiz completion and drop-off by round |
| Guardrail | Onboarding abandonment |
| Guardrail | Day-30 retention, to rule out a novelty bump |
| Guardrail | Hides and "show fewer" in week one |

**Proposed experiment:** an A/B test of current onboarding vs. the quiz vs. the quiz without the humor round, randomized at signup. It hasn't been run.

## Risks

| Risk | Mitigation |
| --- | --- |
| Sharing exposes personal interests | Opt-in, and shows only the persona |
| Sensitive interests (health, politics, identity, adult content) | Never used in quiz pairs or results |
| Quiz fatigue | Capped at 8 quick taps, with progress shown and skip available |
| People pick what sounds good, not what they'll use | Quiz answers are a starting guess that should fade as real behavior comes in |
| Quiet users dislike gamification | Quests are optional |
| Filter bubbles | Two of ten feed posts come from outside the picks |

## Tech

`index.html` is vanilla JavaScript and CSS, with no build step and no dependencies apart from Google Fonts. `posts.js` holds the posts, prepared ahead of time by the Python and LlamaIndex search in [`search/`](search/README.md).

```bash
git clone https://github.com/sunaynab/sunaynab.github.io.git
cd sunaynab.github.io/vibe-check
open index.html
```

## About

Built by **Sunayna Bhikha**, an ML engineer and technical product lead with 8 years in engineering, 5 of them focused on AI and ML. See more at [sunaynabhikha.com](https://sunaynabhikha.com) or reach out on [LinkedIn](https://www.linkedin.com/in/sunaynabhikha).
