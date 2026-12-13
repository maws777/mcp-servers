"""Blind pairs for the human check of prompt v2 (DECISION-prompt-v2.md, rule 3).

Each pair: one day, one model, one v1 answer and one v2 answer, in random
order. The model and the version stay hidden; the key goes to
labels/pairs-key.jsonl, which I don't open before choosing.

Usage: python harness/pairs.py          writes the pairs and the key
       python harness/pairs.py show 1   prints pairs 1-10 as markdown
       python harness/pairs.py score    reads labels/pairs-choice.jsonl
"""

import json
import random
import sys
from math import comb
from pathlib import Path

from show import show

EVAL = Path(__file__).resolve().parent.parent
RUNS = {  # model: (v1 run, v2 run)
    "deepseek": ("20261212T102451Z-deepseek.v3.2", "20261213T171054Z-deepseek.v3.2"),
    "qwen235": ("20261212T103909Z-qwen.qwen3-235b-a22b-2507-v1_0", "20261213T171054Z-qwen.qwen3-235b-a22b-2507-v1_0"),
    "nova": ("20261212T103920Z-eu.amazon.nova-2-lite-v1_0", "20261213T171054Z-eu.amazon.nova-2-lite-v1_0"),
}
SEED = 20261213
KEY = EVAL / "labels" / "pairs-key.jsonl"


def build():
    rng = random.Random(SEED)
    cases = sorted(p.stem for p in (EVAL / "summary" / "cases").glob("*.json"))
    days = cases + rng.sample(cases, 3)  # every day once, 3 twice: 20
    models = [m for _ in range(7) for m in RUNS][:20]
    rng.shuffle(models)
    rng.shuffle(days)
    with open(KEY, "w", encoding="utf-8", newline="\n") as f:
        for i, (case, model) in enumerate(zip(days, models), 1):
            v1 = {"run_id": RUNS[model][0], "case": case, "run": rng.randint(1, 5)}
            v2 = {"run_id": RUNS[model][1], "case": case, "run": rng.randint(1, 5)}
            a, b = (v1, v2) if rng.random() < 0.5 else (v2, v1)
            f.write(json.dumps({"id": f"p{i:02}", "model": model, "A": a, "B": b,
                                "v2": "A" if a is v2 else "B"}) + "\n")
    print(f"20 pairs -> {KEY}")


def show_pairs(batch):
    pairs = [json.loads(l) for l in open(KEY, encoding="utf-8")][(batch - 1) * 10: batch * 10]
    out = []
    for p in pairs:
        a = show({**p["A"], "id": f"{p['id']}  A"}).split("\n\n")
        b = show({**p["B"], "id": "B"}).split("\n\n")
        out.append(f"{a[0]}\n\n**A**\n{a[1]}\n\n**B**\n{b[1]}")
    print("\n\n---\n\n".join(out))


def score():
    key = {p["id"]: p for p in map(json.loads, open(KEY, encoding="utf-8"))}
    choice = [json.loads(l) for l in open(EVAL / "labels" / "pairs-choice.jsonl", encoding="utf-8")]
    decided = [c for c in choice if c["pick"] in ("A", "B")]
    wins = sum(c["pick"] == key[c["id"]]["v2"] for c in decided)
    n = len(decided)
    p = sum(comb(n, k) for k in range(wins, n + 1)) / 2 ** n  # one-sided sign test
    print(f"v2 preferred in {wins}/{n} decided pairs ({len(choice) - n} ties), sign test p = {p:.3f}")
    for c in choice:
        k = key[c["id"]]
        print(f"  {c['id']} {k['model']:9} {k['A']['case']:28} picked {c['pick']}"
              f" = {'v2' if c['pick'] == k['v2'] else ('tie' if c['pick'] not in 'AB' else 'v1')}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "show":
        show_pairs(int(sys.argv[2]))
    elif len(sys.argv) > 1 and sys.argv[1] == "score":
        score()
    else:
        build()
