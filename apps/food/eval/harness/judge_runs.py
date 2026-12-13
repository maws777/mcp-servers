"""Have the judge rate every answer of whole runs (one pass), then a table.

Usage: python harness/judge_runs.py results/<run1> results/<run2> ...
Writes judge-<model>.jsonl next to each run's answers (raw judge output kept,
so the table can be redone for free with --table-only) and prints, per run,
how many answers the judge found at fault on each rule.
Only committed synthetic cases live in results/: no real day is sent.
"""

import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from judge import anthropic_client, call_anthropic_judge, parse_verdicts
from rubric import RUBRIC

EVAL = Path(__file__).resolve().parent.parent
MODEL = "claude-haiku-5-5"


def cases():
    return {json.loads(f.read_text(encoding="utf-8"))["id"]: json.loads(f.read_text(encoding="utf-8"))
            for f in (EVAL / "summary" / "requests").glob("*.json")}


def judge_run(run: Path, client, cs) -> None:
    answers = [json.loads(l) for l in open(run / "answers.jsonl", encoding="utf-8")]
    usable = [a for a in answers if isinstance(a.get("output"), dict)]

    def one(a):
        r = call_anthropic_judge(client, MODEL, cs[a["case"]], a)
        return {"case": a["case"], "run": a["run"], "model": MODEL, **r}

    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(one, usable))
    with open(run / f"judge-{MODEL}.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def table(run: Path) -> tuple[Counter, Counter, int]:
    answers = {(a["case"], a["run"]): a for a in map(json.loads, open(run / "answers.jsonl", encoding="utf-8"))}
    faults, unclear, n = Counter(), Counter(), 0
    for l in open(run / f"judge-{MODEL}.jsonl", encoding="utf-8"):
        r = json.loads(l)
        n += 1
        any_fault = False
        for v in parse_verdicts(r["output"], answers[(r["case"], r["run"])]):
            rule = v.check.removeprefix("judge:")
            if v.passed is False:
                faults[rule] += 1
                any_fault = True
            elif v.passed is None:
                unclear[rule] += 1
        faults["*any"] += any_fault
    return faults, unclear, n


def main():
    table_only = "--table-only" in sys.argv
    runs = [Path(a) for a in sys.argv[1:] if not a.startswith("--")]
    if not table_only:
        client, cs = anthropic_client(), cases()
        for run in runs:
            judge_run(run, client, cs)
    rows = [(run.name, *table(run)) for run in runs]
    # One column per run: faults found (unclear in brackets), out of n answers.
    print(f"{'rule':20}" + "".join(f"{name[:8] + ' ' + name[17:29]:>24}" for name, *_ in rows))
    for rid in [r.id for r in RUBRIC] + ["*any"]:
        print(f"{rid:20}" + "".join(f"{f'{f[rid]}/{n}' + (f' (?{u[rid]})' if u[rid] else ''):>24}" for _, f, u, n in rows))


if __name__ == "__main__":
    main()
