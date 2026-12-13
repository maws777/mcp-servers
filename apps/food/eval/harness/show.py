"""Print a batch of the labeling sample as markdown: the day, then the answer.

The model and why the answer was picked stay hidden (blind labeling).
Usage: python harness/show.py 1 [sample2.jsonl]   (batch 1 = first 10)
"""

import json
import sys
from pathlib import Path

EVAL = Path(__file__).resolve().parent.parent


def answer_of(item):
    for l in open(EVAL / "results" / item["run_id"] / "answers.jsonl", encoding="utf-8"):
        a = json.loads(l)
        if a["case"] == item["case"] and a["run"] == item["run"]:
            return a["output"]


def show(item):
    ctx = json.load(open(EVAL / "summary" / "requests" / f"{item['case']}.json", encoding="utf-8"))["context"]
    st, out = ctx["stats"], answer_of(item)
    when = "journée terminée" if st["journee_terminee"] else f"en cours, il est {st['heure_locale']}"
    goal = st["objectifs"] or {}
    tot = st["total_du_jour"]
    lines = [f"### {item['id']}  ({when})",
             f"**Total** {tot['kcal']} kcal / objectif {goal.get('kcal', 'aucun')} · "
             f"protéines {tot['protein_g']} g / {goal.get('protein_g', 'aucun')}"]
    lines.append("**Repas** " + " · ".join(
        f"{m['heure']} {m['description']} ({m['kcal']})" for m in ctx["repas"]) or "aucun")
    if st["frigo"]:
        lines.append("**Frigo** " + " · ".join(f"{d['nom']} ({d['etat']})" for d in st["frigo"]))
    if ctx["notes_precedentes"]:
        lines.append("**Notes précédentes** " + " · ".join(n["note"] for n in ctx["notes_precedentes"][-3:]))
    lines += ["", f"> **Résumé :** {out['resume']}", f"> **Conseil :** {out['conseil']}"]
    if out.get("note"):
        lines.append(f"> **Note :** {out['note']}")
    return "\n".join(lines)


if __name__ == "__main__":
    batch = int(sys.argv[1])
    name = sys.argv[2] if len(sys.argv) > 2 else "sample.jsonl"
    items = [json.loads(l) for l in open(EVAL / "labels" / name, encoding="utf-8")]
    print("\n\n".join(show(i) for i in items[(batch - 1) * 10: batch * 10]))
