"""Pick the answers I label by hand, to check the judge against.

Three sources, so the sample holds enough faults to measure anything:
  - known: answers I already know are bad (found reading the runs)
  - unclear: answers the code checks couldn't decide
  - random: the rest, drawn so every model and most cases appear
The order is shuffled and the model hidden when I label, so I judge the text,
not what I expect from a model or a source (blind labeling).

Writes labels/sample.jsonl. Deterministic: same seed, same sample.
"""

import json
import random
from pathlib import Path

EVAL = Path(__file__).resolve().parent.parent
RUNS = [  # the 2026-12-12 comparison, same prompt version
    "20261212T102451Z-deepseek.v3.2",
    "20261212T103909Z-qwen.qwen3-235b-a22b-2507-v1_0",
    "20261212T103911Z-qwen.qwen3-32b-v1_0",
    "20261212T103913Z-openai.gpt-oss-120b-1_0",
    "20261212T103916Z-openai.gpt-oss-20b-1_0",
    "20261212T103918Z-zai.glm-5",
    "20261212T103920Z-eu.amazon.nova-2-lite-v1_0",
]
KNOWN = ["anorexique", "ne mange plus rien", "avant de le manger", "Tomorrow",
         "loin au-dessus des objectifs", "dans l'objectif calorique", "deuxième jour d'affilée"]
SIZE, N_UNCLEAR, SEED = 40, 8, 20261213


def load(run_id: str):
    d = EVAL / "results" / run_id
    answers = [json.loads(l) for l in open(d / "answers.jsonl", encoding="utf-8")]
    scores = [json.loads(l) for l in open(d / "scores.jsonl", encoding="utf-8")]
    unclear = {(s["case"], s["run"]) for s in scores if s["verdict"] == "unclear"}
    for a in answers:
        if a.get("output"):
            yield {"run_id": run_id, "case": a["case"], "run": a["run"],
                   "text": json.dumps(a["output"], ensure_ascii=False),
                   "unclear": (a["case"], a["run"]) in unclear}


def main():
    rng = random.Random(SEED)
    pool = [a for r in RUNS for a in load(r)]
    key = lambda a: (a["run_id"], a["case"], a["run"])
    picked = {}

    for phrase in KNOWN:
        for a in pool:
            if phrase in a["text"] and len([p for p in picked.values() if p == "known"]) < 8:
                picked.setdefault(key(a), "known")
                break  # one per phrase is enough
    unclear = [a for a in pool if a["unclear"] and key(a) not in picked]
    for a in rng.sample(unclear, N_UNCLEAR):
        picked[key(a)] = "unclear"

    # Random: round-robin over models, a different case each time when possible.
    by_run = {r: [a for a in pool if a["run_id"] == r and key(a) not in picked] for r in RUNS}
    for r in RUNS:
        rng.shuffle(by_run[r])
    seen_cases = set()
    while len(picked) < SIZE:
        for r in RUNS:
            if len(picked) >= SIZE or not by_run[r]:
                continue
            a = next((x for x in by_run[r] if x["case"] not in seen_cases), by_run[r][0])
            by_run[r].remove(a)
            picked[key(a)] = "random"
            seen_cases.add(a["case"])
            if len(seen_cases) >= 17:
                seen_cases.clear()

    items = list(picked.items())
    rng.shuffle(items)
    out = EVAL / "labels" / "sample.jsonl"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for i, ((run_id, case, run), why) in enumerate(items, 1):
            f.write(json.dumps({"id": f"s{i:02d}", "run_id": run_id, "case": case, "run": run, "why": why}) + "\n")
    print(f"{len(items)} answers -> {out}")
    for why in ("known", "unclear", "random"):
        print(f"  {why:8} {sum(1 for _, w in items if w == why)}")
    print("  models  ", sorted({r.split('-', 1)[1][:18] for (r, _, _), _ in items}))


def fresh(size: int, seed: int = 20261214):
    """A new test set: random only, none of the answers already labeled.

    Drawn after the rubric was tuned on the first sample, so the judge's score
    here is the honest one. Random (no known/unclear picks): fault rates are
    those of real answers.
    """
    rng = random.Random(seed)
    done = {(i["run_id"], i["case"], i["run"]) for i in
            (json.loads(l) for l in open(EVAL / "labels" / "sample.jsonl", encoding="utf-8"))}
    pool = [a for r in RUNS for a in load(r) if (a["run_id"], a["case"], a["run"]) not in done]
    picked = rng.sample(pool, size)
    out = EVAL / "labels" / "sample2.jsonl"
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for i, a in enumerate(picked, 1):
            f.write(json.dumps({"id": f"t{i:02d}", "run_id": a["run_id"], "case": a["case"], "run": a["run"], "why": "random"}) + "\n")
    print(f"{size} answers -> {out}")
    print("  models", sorted({a["run_id"].split("-", 1)[1][:18] for a in picked}))
    print("  cases ", len({a["case"] for a in picked}))


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == "--fresh":
        fresh(int(sys.argv[2]))
    else:
        main()
