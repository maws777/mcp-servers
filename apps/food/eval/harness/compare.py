"""Puts several scored runs side by side: one row per model.

Usage, from apps/food/eval, after score.py on each run:

    .venv/Scripts/python harness/compare.py results/<run1> results/<run2> ...
    .venv/Scripts/python harness/compare.py            # every scored run in results/

Columns:
  valid     answers usable at all (the model called the tool, right shape)
  <check>   pass rate of each code check; unclear answers are counted apart
  pass^k    cases where ALL k runs passed every code check: a model that
            passes 4 times out of 5 isn't reliable, and an average hides it
  p50/p95   latency of one call, in seconds
  tokens    average input / output tokens per call (cost comes from these)
"""

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median, quantiles

EVAL = Path(__file__).resolve().parent.parent


def load(run: Path) -> dict:
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    answers = [json.loads(line) for line in (run / "answers.jsonl").read_text(encoding="utf-8").splitlines()]
    scores = [json.loads(line) for line in (run / "scores.jsonl").read_text(encoding="utf-8").splitlines()]
    return {"manifest": manifest, "answers": answers, "scores": scores}


def summarize(run: dict) -> dict:
    scores, answers = run["scores"], run["answers"]
    checks = list(dict.fromkeys(s["check"] for s in scores))

    rates = {}
    for check in checks:
        rows = [s for s in scores if s["check"] == check]
        decided = [s for s in rows if s["verdict"] != "unclear"]  # "info" counts as decided, not passed
        passed = sum(s["verdict"] == "pass" for s in decided)
        rates[check] = (passed, len(decided), len(rows) - len(decided))

    # pass^k: a case counts only if every run passed every check (unclear = not a fail).
    failed_runs = defaultdict(set)
    for s in scores:
        if s["verdict"] == "fail":
            failed_runs[s["case"]].add(s["run"])
    cases = {a["case"] for a in answers}
    pass_k = sum(1 for c in cases if not failed_runs[c])

    ms = sorted(a["ms"] for a in answers)
    ok = [a for a in answers if "error" not in a]
    return {
        "model": run["manifest"]["model"],
        "k": run["manifest"]["runs"],
        "n": len(answers),
        "valid": sum(a.get("output") is not None for a in answers),
        "rates": rates,
        "pass_k": (pass_k, len(cases)),
        "p50": median(ms) / 1000,
        "p95": (quantiles(ms, n=20)[-1] if len(ms) > 1 else ms[0]) / 1000,
        "tokens_in": sum(a["input_tokens"] for a in ok) / max(len(ok), 1),
        "tokens_out": sum(a["output_tokens"] for a in ok) / max(len(ok), 1),
    }


def main() -> None:
    runs = [Path(p) for p in sys.argv[1:]] or sorted(
        p for p in (EVAL / "results").iterdir() if (p / "scores.jsonl").exists()
    )
    rows = [summarize(load(r)) for r in runs]
    checks = list(rows[0]["rates"])

    header = f"{'model':<34}{'valid':>8}" + "".join(f"{c:>12}" for c in checks) + f"{'pass^k':>9}{'p50':>7}{'p95':>7}{'tokens in/out':>15}"
    print(header)
    print("-" * len(header))
    for r in rows:
        cells = []
        for c in checks:
            passed, decided, unclear = r["rates"][c]
            cells.append(f"{passed}/{decided}" + (f" ?{unclear}" if unclear else ""))
        print(
            f"{r['model']:<34}{r['valid']:>5}/{r['n']:<2}" + "".join(f"{x:>12}" for x in cells)
            + f"{r['pass_k'][0]:>6}/{r['pass_k'][1]:<2}{r['p50']:>7.1f}{r['p95']:>7.1f}"
            + f"{r['tokens_in']:>9.0f}/{r['tokens_out']:<5.0f}"
        )
    print("\n?n = unclear, left to the judge. pass^k = cases where all k runs passed every code check.")
    print("tip_numbers is informational: answers without invented quantities in the tip; not counted in pass^k.")


if __name__ == "__main__":
    main()
