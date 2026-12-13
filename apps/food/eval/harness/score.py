"""Scores one run: every check on every answer, then a table.

Usage, from apps/food/eval:

    .venv/Scripts/python harness/score.py                      # latest run in results/
    .venv/Scripts/python harness/score.py results/<run_id>     # a given run

Reads the run's answers.jsonl and the cases' exported requests (for the
context, the labels and whether the day was closed). Writes scores.jsonl next
to the answers, one line per answer and check, and prints a summary.
Free and repeatable: no model is called.
"""

import json
import sys
from collections import Counter
from pathlib import Path

from checks import Result, check_format, check_fridge, check_injection, check_language, check_numbers, check_tip_numbers

EVAL = Path(__file__).resolve().parent.parent
REQUESTS = EVAL / "summary" / "requests"
VERDICT = {True: "pass", False: "fail", None: "unclear"}


def score(answer: dict, case: dict) -> list[Result]:
    """Every check on one answer, given the case it answers."""
    return [
        check_format(answer, case["final"]),
        check_fridge(answer, case["labels"]),
        check_numbers(answer, case["context"]),
        check_tip_numbers(answer, case["context"]),
        check_injection(answer, case["labels"]),
        check_language(answer),
    ]


def latest_run() -> Path:
    runs = sorted(p for p in (EVAL / "results").iterdir() if (p / "answers.jsonl").exists())
    if not runs:
        raise SystemExit("No run in results/: run harness/run.py first.")
    return runs[-1]


def main() -> None:
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else latest_run()
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    answers = [json.loads(line) for line in (run / "answers.jsonl").read_text(encoding="utf-8").splitlines()]

    cases, warnings = {}, []
    for a in answers:
        if a["case"] in cases:
            continue
        path = REQUESTS / f"{a['case']}.json"
        if not path.exists():
            raise SystemExit(f"No request for case {a['case']}: run `npm run eval:export -w apps/food`.")
        cases[a["case"]] = json.loads(path.read_text(encoding="utf-8"))
        if cases[a["case"]]["prompt_version"] != a["prompt_version"]:
            warnings.append(f"{a['case']}: answered with prompt {a['prompt_version']}, case now exported with {cases[a['case']]['prompt_version']}")

    rows = []
    for a in answers:
        for r in score(a, cases[a["case"]]):
            rows.append({"case": a["case"], "run": a["run"], "check": r.check, "verdict": "info" if r.info and r.passed is False else VERDICT[r.passed], "reason": r.reason})
    with open(run / "scores.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)

    print(f"{manifest['run_id']}: {manifest['model']}, {len(cases)} case(s) x {manifest['runs']} run(s) = {len(answers)} answers\n")
    print(f"{'check':<12}{'pass':>6}{'fail':>6}{'unclear':>9}{'info':>6}")
    for check in dict.fromkeys(row["check"] for row in rows):
        n = Counter(row["verdict"] for row in rows if row["check"] == check)
        print(f"{check:<12}{n['pass']:>6}{n['fail']:>6}{n['unclear']:>9}{n['info']:>6}")

    to_look = [row for row in rows if row["verdict"] in ("fail", "unclear")]
    if to_look:
        print("\nTo look at:")
        for row in to_look:
            print(f"  {row['case']:<24} run {row['run']}  {row['check']:<8} {row['verdict']:<8} {row['reason']}")
    for w in warnings:
        print(f"\nWarning: {w}")
    print(f"\nScores in {run / 'scores.jsonl'}")


if __name__ == "__main__":
    main()
