"""Have the judge rate the labeled sample, several passes, raw outputs kept.

Usage: python harness/judge_run.py --model claude-haiku-5-5 --passes 2 [--sample sample2.jsonl --tag -v3-fresh]
Writes labels/judge-<model>.jsonl: one line per (answer, pass) with the raw
judge output, so agree.py can be rerun for free.
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from judge import anthropic_client, call_anthropic_judge
from show import answer_of

EVAL = Path(__file__).resolve().parent.parent


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="claude-haiku-5-5")
    p.add_argument("--passes", type=int, default=2)
    p.add_argument("--sample", default="sample.jsonl")
    p.add_argument("--tag", default="", help="suffix of the output file, e.g. -v3-fresh")
    args = p.parse_args()

    items = [json.loads(l) for l in open(EVAL / "labels" / args.sample, encoding="utf-8")]
    client = anthropic_client()

    def one(job):
        item, n = job
        case = json.load(open(EVAL / "summary" / "requests" / f"{item['case']}.json", encoding="utf-8"))
        answer = {"output": answer_of(item)}
        r = call_anthropic_judge(client, args.model, case, answer)
        return {"id": item["id"], "pass": n, "model": args.model, **r}

    jobs = [(i, n) for n in range(1, args.passes + 1) for i in items]
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(one, jobs))

    out = EVAL / "labels" / f"judge-{args.model}{args.tag}.jsonl"
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    errors = [r for r in rows if r["output"] is None]
    tin = sum(r.get("input_tokens", 0) for r in rows)
    tout = sum(r.get("output_tokens", 0) for r in rows)
    print(f"{len(rows)} judgments -> {out}")
    print(f"no output: {len(errors)}  {[(r['id'], r.get('stop_reason'), r.get('error', '')[:80]) for r in errors]}")
    print(f"tokens in/out: {tin}/{tout}")


if __name__ == "__main__":
    main()
