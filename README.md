# Fine Print Time Machine

**Savant reads the privacy policies of 21 platforms, as they stood every six months since 2022, in a single request, and finds the patterns that only show up when you read them all at once.**

Built for the SubQ Contextmaxxing Competition, **Best Document Intelligence ($5,000 prize)**.

**Project owner and competition entrant:** Fawaz Ibrahim.

**[Live site](https://fine-print-time-machine.vercel.app)** · **[Demo video (1:34)](docs/demo.mp4)** · [Ask Savant live](https://fine-print-time-machine.vercel.app/#try)

[![Fine Print Time Machine](docs/img/1-hero.png)](https://fine-print-time-machine.vercel.app)

**X entry post:** [View the original SubQ competition post](https://x.com/fawaztechyt_/status/2133097719883538494).


## The problem

Nobody reads privacy policies. They are long, dull and edited constantly, and the facts that matter are rarely in one document. They are in the *differences*: which platforms say they train AI on your posts, who keeps your data after you delete your account, who lets you opt out, and how the wording changed over the years.

A keyword search or a retrieval tool can only fetch passages that already match your query. You cannot search for a pattern you do not know exists, and you cannot compare 21 documents across 4 years by fetching a few paragraphs.

## How Savant solves it

**Savant integration:** The app calls `https://api.subq.ai/v1/responses` with `subq-savant-1.4`. Each question sends all 134 policy snapshots (about 2.05M tokens) together in one request, rather than splitting the policies into chunks or retrieving a few passages.

Savant's 4M-token context window lets us put **all 134 policy versions of 21 platforms (about 2.05 million tokens) into one request** and ask questions across the whole corpus. No chunking, no embeddings, no retrieval step to miss the thing that matters.

| | |
|---|---|
| Corpus | 21 platforms, 134 distinct policy versions, 2.05M tokens |
| Model | `subq-savant-1.4`, one request per question, full corpus every time |
| Run behind the site | 14 topic questions, each over the full corpus (28 min wall time, two at a time) |
| Result | 55 findings, 185 quotes, every quote verified against its cited platform snapshot and date |

Platforms: BeReal, Bluesky, Facebook, Instagram, LinkedIn, Mastodon, Pinterest, Quora, Reddit, Snapchat, Spotify, Telegram, Threads, TikTok, TruthSocial, Tumblr, Twitch, Twitter, WhatsApp, X, YouTube.

![How it works](docs/img/2-how-it-works.png)

## Not trusting the model

A model reading 2 million tokens writes persuasive stories, so nothing is published on its word alone.

1. **Read everything** in one request (Savant).
2. **Platform-scoped quote check** (code). Every quote must appear word for word in the policy of the platform it is credited to. Invented, misattributed and out-of-dataset quotes are dropped.
3. **Claim judge** (Savant, small request). It sees only the surviving quotes and rewrites each headline and insight to say no more than the quotes prove. In this run it rewrote **38 of 55** first drafts that overclaimed. The site shows "Savant's first draft said…" and why it was trimmed.

![A finding with the exact words](docs/img/3-finding-exact-words.png)

## What it found

55 findings over 14 topics: AI training, AI chats, faces and biometrics, location, kids and teens, sharing and selling, keeping and deleting, government requests, transfers and legal basis, opt-outs, sensitive data, paid tiers, profiling, and data on other people. A few examples, each backed by quotes you can open on the site:

- Quora and LinkedIn offer settings opt-outs for AI training, while Pinterest trains machine-learning models on Pins regardless of when they were posted.
- Facebook says it does not sell information, while Tumblr and Pinterest say some sharing may be considered a "sale".
- Browser Do Not Track signals are not honored, while Global Privacy Control is treated as an opt-out.
- IP addresses are used to estimate location even when precise location sharing is off.
- Deleting an account can leave posts, messages and reblogs visible.

## Replay the run

The site shows the real numbers from the run: 14 requests, 117 to 334 seconds each, and the exact prompt sent to Savant.

![Replay the run](docs/img/4-replay-the-run.png)

## Ask Savant yourself (live)

The site has a live box (`api/ask.js`). Pick one platform, compare a few, or put **all 21 in front of Savant at once**. Every quote it returns is re-checked word for word against the policy before it is shown.

![Ask Savant](docs/img/5-ask-savant.png)

**Production spot-check (18 Dec 2026):** A live TikTok question sent 121,169 tokens and completed in 22 seconds. All 4 returned evidence quotes matched the cited TikTok policy snapshots; none were rejected. Earlier measurements: one platform 8 to 40 s (Facebook, the biggest, 39 s), three platforms 17 to 31 s, and all 21 platforms (2.05M tokens) 25 to 75 s. These are observed runs, not response-time guarantees. Visitors can use a saved example for an instant answer, or ask their own live question (each visitor gets a few per hour). It needs `SUBQ_API_KEY` as a server environment variable.

## Run it yourself

```bash
# 1. policy snapshots (needs a clone of the Platform Governance Archive; see pipeline/snapshots.py)
python pipeline/snapshots.py
# 2. ask Savant and verify
export SUBQ_API_KEY=...            # sent as a Bearer header
python pipeline/ask.py             # all 14 topics
python pipeline/ask.py --rejudge   # re-run only the judge pass on saved raw outputs
# 3. build the site
python pipeline/build_site.py      # writes site/index.html
```

Layout: `pipeline/` (snapshots, Savant questions, verification, site build), `data/` (the 2.05M-token corpus, findings, run log), `site/` (the static site), `api/` (the live Ask Savant function), `docs/` (screenshots and demo video).

## What we learned about Savant

| Measured | Result |
|---|---|
| Reading ~900K tokens and answering a simple question | ~31 s |
| Open-ended "find every contradiction" | often spent its whole budget on reasoning and returned nothing |
| Precise, scoped questions | worked, 1 to 5 min over 2M tokens, 8 to 40 s over a single platform |

So the pre-built findings come from precise questions, and the live box scopes questions to what finishes in under two minutes.

## Honest limits

- Policies are sampled every six months, so dates mean "as of that snapshot", not "the day it changed".
- Savant sometimes returns nothing on hard open-ended questions; the pipeline retries with a larger budget.
- Summaries are AI-generated and checked against the quoted text. They are not legal advice. Read the quotes.

## Tests

```bash
python -m unittest discover -s tests
```

## Data and credit

Policy texts come from the [Platform Governance Archive](https://github.com/OpenTermsArchive/pga-versions) by [Open Terms Archive](https://opentermsarchive.org), under the [ODC-By](https://opendatacommons.org/licenses/by/1-0/) licence.

## AI assistance

AI tools were used to assist with parts of the implementation, debugging and documentation. The project direction and final submission are by Fawaz Ibrahim.
