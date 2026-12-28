"""What 1,440 runs could cost, from the round 3 token counts in usage3.jsonl.

What `tokens` is: the total the harness printed for each sub-agent, one number per run
(RESULTS3.md, "Cost"). The harness does not say how it adds it up, and the repository has no
per-call log, so what the counter measures is not established. The numbers fit the size of the
context at the last model call better than a sum over calls: across the 55 runs tokens = about 65.6k + 1.1k per tool call (r = 0.90), so
a run with 31 tool calls ends near 100k. A sum over calls would grow with the square of the
number of calls. This script assumes that reading; if it is wrong, the costs are wrong. Needs Python 3.10+.

Model of one run: n = tool_uses + 1 model calls. The context starts at `start` tokens (default:
the intercept of the fit above) and grows linearly to `tokens`. Every call sends the whole
context again as input. Output per run is `out_share` of the growth (default 1.0: all of it,
which overstates output).

- no cache: every call's whole context is billed at the input price;
- cache: each call reads the previous call's context from the cache and writes the new part.

Prices are arguments, in USD per million tokens. Check them on the day:
  Anthropic https://platform.claude.com/docs/en/about-claude/pricing (read 2026-12-27):
    Claude Opus 5.5 input 4, 5-minute cache write 5, cache hit 0.20, output 20.
  OpenAI https://developers.openai.com/api/docs/pricing (read 2026-12-27, standard tier):
    gpt-6.3-astra input 8, cached input 0.40, output 40; no separate cache write price.

Usage:
  python cost.py                                   # the two price sets above
  python cost.py --price NAME IN WRITE HIT OUT     # repeatable; replaces the defaults
  python cost.py --start 50000 --out-share 0.5 --runs 960 --also
"""
import argparse
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_PRICES = [
    ("Claude Opus 5.5", 4.0, 5.0, 0.20, 20.0),
    ("gpt-6.3-astra", 8.0, 8.0, 0.40, 40.0),
]


def run_tokens(tokens, tool_uses, start, out_share):
    """Billed token totals for one run: (input, cache_write, cache_read, output)."""
    n = tool_uses + 1
    start = min(start, tokens)
    g = (tokens - start) / n
    contexts = [start + k * g for k in range(n)]
    no_cache_in = sum(contexts)
    write = start + (n - 1) * g
    read = sum(contexts[:-1])
    return no_cache_in, write, read, out_share * (tokens - start)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--usage", default=str(HERE / "usage3.jsonl"))
    ap.add_argument("--runs", type=int, default=1440)
    ap.add_argument("--start", type=float, default=None, help="tokens at the first call")
    ap.add_argument("--out-share", type=float, default=1.0)
    ap.add_argument("--cap", type=float, default=3000.0)
    ap.add_argument("--also", type=int, nargs="*", default=[960, 800], help="smaller designs to price")
    ap.add_argument("--price", nargs=5, action="append", metavar=("NAME", "IN", "WRITE", "HIT", "OUT"))
    a = ap.parse_args()

    use = [json.loads(line) for line in open(a.usage, encoding="utf-8") if line.strip()]
    tok = [u["tokens"] for u in use]
    tools = [u["tool_uses"] for u in use]
    fit = statistics.linear_regression(tools, tok)
    start = fit.intercept if a.start is None else a.start
    prices = [(p[0], *map(float, p[1:])) for p in a.price] if a.price else DEFAULT_PRICES

    per = [run_tokens(t, k, start, a.out_share) for t, k in zip(tok, tools)]
    m = [statistics.mean(col) for col in zip(*per)]
    print(f"{len(use)} runs in {Path(a.usage).name}: mean {statistics.mean(tok) / 1e3:.1f}k tokens, "
          f"mean {statistics.mean(tools):.1f} tool calls")
    print(f"fit: tokens = {fit.intercept / 1e3:.1f}k + {fit.slope / 1e3:.2f}k x tool calls, "
          f"r = {statistics.correlation(tools, tok):.2f}; start = {start / 1e3:.1f}k")
    print(f"per run, estimated: {m[0] / 1e3:.0f}k input without cache; with cache {m[1] / 1e3:.0f}k written "
          f"+ {m[2] / 1e3:.0f}k read; {m[3] / 1e3:.1f}k output")
    flag = lambda x: f"{x:,.0f}" + (" (over cap)" if x > a.cap else "")
    each = []
    for name, p_in, p_w, p_hit, p_out in prices:
        out = m[3] * p_out
        each.append((name, (m[0] * p_in + out) / 1e6, (m[1] * p_w + m[2] * p_hit + out) / 1e6))
    print(f"\nUSD, cap {a.cap:,.0f}. One row per model with all runs on it, then the runs split evenly "
          "between the models listed (the proposed design has two agents).\n")
    print("| Runs | Model | No cache | With cache |")
    print("|---|---|---|---|")
    for runs in sorted({a.runs, *a.also}, reverse=True):
        for name, nc, c in each:
            print(f"| {runs} | {name} | {flag(runs * nc)} | {flag(runs * c)} |")
        if len(each) > 1:
            nc = runs * statistics.mean(e[1] for e in each)
            c = runs * statistics.mean(e[2] for e in each)
            print(f"| {runs} | split evenly | {flag(nc)} | {flag(c)} |")


if __name__ == "__main__":
    main()
