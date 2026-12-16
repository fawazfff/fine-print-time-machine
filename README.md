# Fine Print Time Machine

**Savant reads the privacy policies of 21 platforms, as they stood every six months since 2022, in a single request, and finds the patterns that only show up when you read them all at once.**

Built for the Contextmaxxing Competition (Best Document Intelligence). #BuiltWithSavant

**Live site:** https://fine-print-time-machine.vercel.app · **Demo video / X post:** _added after posting_

## Why this needs a 4M-token window

Privacy policies are long, dull, and edited constantly. The interesting facts are not in any one document:

- "Which platforms started describing AI training, and how differently do they word it?"
- "Where is face scanning now used for age checks?"
- "Whose retention periods look nothing like the others?"

A keyword or retrieval tool can only fetch passages that already match your query. You cannot search for a pattern you do not know exists. Here Savant sees **all 134 policy versions of 21 platforms (about 2.05 million tokens) in one request** and compares them against each other.

## How Savant is used

`pipeline/ask.py` sends the whole corpus (`data/policies_snapshots.txt`) plus one question per topic (14 topics) in a single request each, using `subq-savant-1.4` at low reasoning effort, and asks for findings with exact quotes.

We measured what Savant is good and bad at on the way, and designed around it:

| Measured | Result |
|---|---|
| Reading ~900K tokens and answering a simple question | ~31 s |
| Open-ended "find every contradiction" | often spent its whole budget thinking and returned nothing |
| Precise, scoped questions | worked, ~1-5 min each |

So the site is pre-built from precise questions, not live open-ended search.

## Try it live

The site has an "Ask Savant yourself" box (`api/ask.js`). Pick a platform, ask a question: Savant reads that platform's whole policy history (up to ~450K tokens) in one request, typically 10 to 40 seconds, and every quote it returns is re-checked word for word against the policy before it is shown. Needs `SUBQ_API_KEY` set as a server environment variable.

## Not trusting the model: the verification pipeline

A model reading 2 million tokens writes persuasive stories, so nothing is published on its word alone:

1. **Read everything** in one request (Savant).
2. **Platform-scoped quote check** (code). Every quote must appear word for word in the policy of the platform it is credited to. Invented, misattributed and out-of-dataset quotes are dropped.
3. **Claim judge** (Savant, small request). It sees only the surviving quotes and rewrites each headline and insight to say no more than the quotes prove. In our first run it judged 14 of 16 first drafts as overclaiming (for example "first to…" and "every platform…" claims the quotes did not show). The site shows "Savant's first draft said…" and why it was trimmed.

## Run it

```bash
# 1. policy snapshots (needs a clone of the Platform Governance Archive; see pipeline/snapshots.py)
# 2. ask Savant and verify
export SUBQ_API_KEY=...   # the code sends it as a Bearer header; a proxy can inject it instead
python pipeline/ask.py             # all topics
python pipeline/ask.py --rejudge   # re-run only the judge pass on saved raw outputs
# 3. build the site
python pipeline/build_site.py      # writes site/index.html
```

## Honest limits

- Policies are sampled every six months, so dates mean "as of that snapshot", not "the day it changed".
- Savant sometimes returns nothing on hard open-ended questions; we retry with a larger budget.
- Summaries are AI-generated and checked against the quoted text. They are not legal advice. Read the quotes.

## Data and credit

Policy texts come from the [Platform Governance Archive](https://github.com/OpenTermsArchive/pga-versions) by [Open Terms Archive](https://opentermsarchive.org), under the [ODC-By](https://opendatacommons.org/licenses/by/1-0/) licence.
