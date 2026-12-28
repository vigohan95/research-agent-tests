# What 1,440 runs could cost

`python pilot/cost.py` prints the table below from `usage3.jsonl` (55 round 3 runs). Prices
are its arguments; the defaults were read on 2026-12-27 from
[Anthropic's pricing page](https://platform.claude.com/docs/en/about-claude/pricing) (Claude
Opus 5.5: $4 input, $5 5-minute cache write, $0.20 cache hit, $20 output per million tokens) and
[OpenAI's](https://developers.openai.com/api/docs/pricing) (gpt-6.3-astra, standard tier: $8
input, $0.40 cached input, $40 output). gpt-6.3-astra stands in for an expensive second agent;
the proposal names the two agents in month 1.

## What the token count is

One number per run, the total the harness printed for each sub-agent (`RESULTS3.md`, "Cost").
The harness does not document how it adds it up and there is no per-call log, so this is a
reading, not a fact: the counts behave like the context size at the last model call. Over the
55 runs, tokens = 65.6k + 1.10k per tool call (r = 0.90); a sum over calls would grow with the
square of the number of calls. A run with 11 tool calls makes about 12 model calls and sends
its whole context each time, so it bills about 867k input tokens, not 78k.

`cost.py` assumes the context grows linearly from 65.6k to the recorded total and counts all
of the growth as output too (11.9k per run), which overstates output.

## Table

| Runs | Model | No cache | With cache |
|---|---|---|---|
| 1440 | Claude Opus 5.5 | 5,339 (over cap) | 1,123 |
| 1440 | gpt-6.3-astra | 10,679 (over cap) | 2,026 |
| 1440 | split evenly | 8,009 (over cap) | 1,574 |
| 960 | Claude Opus 5.5 | 3,560 (over cap) | 749 |
| 960 | gpt-6.3-astra | 7,119 (over cap) | 1,350 |
| 960 | split evenly | 5,339 (over cap) | 1,050 |
| 800 | Claude Opus 5.5 | 2,966 | 624 |
| 800 | gpt-6.3-astra | 5,933 (over cap) | 1,125 |
| 800 | split evenly | 4,450 (over cap) | 875 |

USD. "With cache": each call reads the previous call's context from the prompt cache and writes
only the new part.

## Against the $3,000 cap

The proposal budgets USD 3,000 for model usage, capped, and says: "If this slips or the cost
exceeds budget, I will cut repeats from 3 to 2 (960 runs), then cases from 60 to 50 (800
runs)". Metering billed cost for both models is a month 1 gate.

Without prompt caching the full design does not fit: about $8,000 split over two agents, and
both cuts together still leave $4,450. With caching, which both APIs offer for an agent loop
that resends the same prefix, 1,440 runs come to about $1,600 on this reading. So caching is
not optional in the runner, and the month 1 metering decides whether the reading above holds.

These numbers take the 65.6k start (the pilot harness's system prompt, tools and task) as it
was, though a headless runner's will differ, use one agent's token counts for both models, and
assume 60 cases cost what these 19 did. `python pilot/cost.py --start 30000` or `--out-share 0.3` shows how they move.
