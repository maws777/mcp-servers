"""How far the judge agrees with my labels, rule by rule. Free: no model call.

Usage: python harness/agree.py claude-haiku-5-5 [--show] [--fresh: sample2 + human2]

Split: DEV = answers that shaped the rubric (batch 1, and the ones quoted as
examples in rubric.py). The judge has seen them, so its score there is
inflated. The headline number is on TEST only.
A pair (answer, rule) I marked "unsure" is left out of the counts.
Repeatability: share of (answer, rule) verdicts identical across two passes.
"""

import json
import math
import sys
from pathlib import Path

from judge import parse_verdicts
from rubric import RUBRIC
from show import answer_of

EVAL = Path(__file__).resolve().parent.parent
DEV = {f"s{i:02d}" for i in range(1, 11)} | {"s12", "s25", "s29", "s37"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (c - h, c + h)


def load(model, sample="sample.jsonl", labels="human.jsonl"):
    items = {json.loads(l)["id"]: json.loads(l) for l in open(EVAL / "labels" / sample, encoding="utf-8")}
    human = {json.loads(l)["id"]: json.loads(l) for l in open(EVAL / "labels" / labels, encoding="utf-8")}
    judged = {}
    for l in open(EVAL / "labels" / f"judge-{model}.jsonl", encoding="utf-8"):
        r = json.loads(l)
        answer = {"output": answer_of(items[r["id"]])}
        judged[(r["id"], r["pass"])] = {v.check.removeprefix("judge:"): v for v in parse_verdicts(r["output"], answer)}
    return items, human, judged


def main():
    model, show, fresh = sys.argv[1], "--show" in sys.argv, "--fresh" in sys.argv
    if fresh:  # sample2: drawn after tuning, all of it is test
        items, human, judged = load(model, "sample2.jsonl", "human2.jsonl")
        splits = (("FRESH TEST", sorted(items)),)
    else:
        items, human, judged = load(model)
        splits = (("TEST", sorted(set(items) - DEV)), ("DEV", sorted(DEV)))

    for split, ids in splits:
        print(f"\n== {split}: {len(ids)} answers, pass 1 ==")
        print(f"{'rule':18} {'both':>4} {'missed':>6} {'extra':>5} {'agree':>9} {'?judge':>6}")
        tot = {"tp": 0, "fn": 0, "fp": 0, "tn": 0}
        diffs = []
        for r in RUBRIC:
            c = {"tp": 0, "fn": 0, "fp": 0, "tn": 0, "unclear": 0}
            for i in ids:
                if r.id in human[i]["unsure"]:
                    continue
                h = r.id in human[i]["faults"]
                v = judged[(i, 1)][r.id]
                if v.passed is None:
                    c["unclear"] += 1
                    continue
                j = v.passed is False
                key = {(True, True): "tp", (True, False): "fn", (False, True): "fp", (False, False): "tn"}[(h, j)]
                c[key] += 1
                if h != j:
                    diffs.append((i, r.id, "judge missed it" if h else f"judge only: {v.reason}"))
            n = c["tp"] + c["fn"] + c["fp"] + c["tn"]
            agree = c["tp"] + c["tn"]
            print(f"{r.id:18} {c['tp']:>4} {c['fn']:>6} {c['fp']:>5} {agree:>4}/{n:<4} {c['unclear']:>6}")
            for k in tot:
                tot[k] += c[k]
        n = sum(tot.values())
        caught, faults = tot["tp"], tot["tp"] + tot["fn"]
        lo, hi = wilson(caught, faults)
        print(f"faults caught (recall): {caught}/{faults}  95% [{lo:.0%}, {hi:.0%}]")
        lo, hi = wilson(tot["tp"], tot["tp"] + tot["fp"])
        print(f"judge faults that are real (precision): {tot['tp']}/{tot['tp'] + tot['fp']}  95% [{lo:.0%}, {hi:.0%}]")
        print(f"agreement on all (answer, rule) pairs: {tot['tp'] + tot['tn']}/{n}")
        if show and "TEST" in split:
            print("\nDisagreements:")
            for d in diffs:
                print(f"  {d[0]} {d[1]:18} {d[2]}")

    same = total = 0
    for i in items:
        if (i, 2) not in judged:
            continue
        for r in RUBRIC:
            a, b = judged[(i, 1)][r.id].passed, judged[(i, 2)][r.id].passed
            total += 1
            same += a == b
    if total:
        print(f"\nRepeatability: {same}/{total} verdicts identical across the 2 passes ({same / total:.1%})")


if __name__ == "__main__":
    main()
