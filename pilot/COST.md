# What 1,440 runs could cost

`python pilot/cost.py` (Python 3.10+, standard library only) prints the table below from
`usage3.jsonl` (55 round 3 runs). Prices are its arguments; the defaults were read on 2026-12-27 from
[Anthropic's pricing page](https://platform.claude.com/docs/en/about-claude/pricing) (Claude
Opus 5.5: $4 input, $5 5-minute cache write, $0.20 cache hit, $20 output per million tokens) and
[OpenAI's](https://developers.openai.com/api/docs/pricing) (gpt-6.3-astra, standard tier: $8
input, $0.40 cached input, $40 output). gpt-6.3-astra stands in for an expensive second agent;
the proposal names the two agents in month 1.

## What the token count is

The harness printed one token total per sub-agent (`RESULTS3.md`, "Cost"). It does not
document how that total is calculated, and there is no per-call log. Over the 55 runs, tokens =
65.6k + 1.10k per tool call (r = 0.90). That fits the context size at the last model call (a sum
over calls would grow with the square of the number of calls), but it does not establish what
the counter measures.

For budgeting, `cost.py` treats the total as the final context size, assumes one model call per
tool call plus a final one, and assumes the whole context is sent each time. Under these
assumptions a run sends about 867k input tokens before caching, not 78k. The context is taken
to grow linearly from 65.6k to the recorded total, and all of the growth is also counted as
output (11.9k per run), which overstates output.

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

With runs split evenly between the two models, a run costs about $5.56 without caching and
$1.09 with the previous context read from the cache. The cap allows $2.08 per run for 1,440
runs, $3.125 for 960 and $3.75 for 800, before any other model spend. So the full design needs
about 78% of the modelled cache saving, and even the smallest needs about 41%. The month 1
metering shows which design fits. If the measured average is above $3.75, the two cuts together
do not bring the study within budget at these prices.

These numbers take the 65.6k start (the pilot harness's system prompt, tools and task) as it
was, though a headless runner's will differ, use one agent's token counts for both models, and
assume 60 cases cost what these 19 did. `python pilot/cost.py --start 30000` or
`--out-share 0.3` shows how they move.
