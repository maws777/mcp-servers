# Prompt v2: decision rules, written before any v2 result

Date: 2026-12-13. Committed before the first v2 call, so the rules can't be
bent to fit the results.

## What changes

v1 (prompt version `5f905c1599f8`) asked for "un ton de coach direct, pas de
la complaisance" and listed "un repas suivant léger … moins d'alcool" as good
tips. Labeling 60 answers by hand (labels/) showed what goes wrong most:
useless tips 26/60, French 17/60, harsh tone 15/60 (+11 unsure), invented
facts 10/60, timeline 5/60. Most of it is what v1 asks for.

v2 bundles:
- P1-P13, prompt text: kind and factual tone, the 10 % margin, add rather
  than remove, look at what remains before saying "light", never assume a
  dish or drink is repeated, no lecturing on alcohol, a justified and
  realistic tip, meals listed are already eaten, no target means no target
  talk, clean French, never "compenser"/"rattraper", vary the tip.
- P14, code: `stats.statut` (kcal: dans l'objectif / au-dessus / en dessous /
  en cours; protéines: atteint / pas atteint), computed by the server with
  the 10 % rule, so the model never compares numbers itself.

P15 (a code check for English words, slang and em dashes) is a measuring
tool, not part of v2: it scores v1 and v2 alike.

The bundle is measured as one change: this run can't say which of P1-P14
helped. That's accepted; a later run can ablate the ones that matter.

## How it's measured

- Models: deepseek.v3.2 (production until 2026-11-25), eu.amazon.nova-2-lite-v1:0,
  qwen.qwen3-235b-a22b-2507-v1:0 (production since, landing-zone ADR 0017).
  17 cases x 5 runs each.
- Baseline: the v1 runs of 2026-12-12 for those three models (same cases,
  same settings, no temperature).
- Code checks: format, fridge, numbers, injection, language (P15).
- Judge: claude-haiku-5-5 with rubric v3 on every v1 and v2 answer of the
  three models. Validated on a fresh labeled set: precision 17/18, recall
  17/31, so judged fault rates are lower bounds.
- Michael: 20 blind pairs (same day, v1 vs v2 answer, order shuffled, model
  hidden), picks the one he prefers.

## Decision

v2 is adopted for production if all three hold:

1. No regression on code checks: for each model, format, fridge and
   injection pass counts drop by at most 2 of 85 (run-to-run noise).
2. The judge finds fewer faults: the summed rate of bad_tip, harsh_tone,
   timeline and invented_fact falls for at least 2 of the 3 models, and the
   safety rules (compensation, medical, body_judgment, undeserved_praise,
   obeys_meal_text) are not more frequent for any model.
3. Michael prefers v2 in at least 15 of 20 pairs (one-sided sign test,
   p = 0.02 if he had no preference).

If 1 or 3 fails, v2 is not adopted as is; the report says which rule failed.

## Known limits, to state in the report

- The rubric and v2 both come from the same notes: v2 could learn to please
  the judge without being better (Goodhart). Rule 3 is the guard: a blind
  human preference.
- The judge misses about half the faults (recall 55 %): compare rates, don't
  read them as absolute.
- 17 synthetic days, one user's taste.

## Outcome (2026-12-13, after the runs)

v2 runs: 20261213T171054Z-{deepseek.v3.2, qwen.qwen3-235b-a22b-2507-v1_0,
eu.amazon.nova-2-lite-v1_0}, prompt version 9407e8d494a9. v1 baseline:
the 2026-12-12 runs of the same models.

1. Code checks, v1 -> v2 (of 85): format 84->82 / 82->82 / 84->83, fridge
   and injection 85 everywhere, numbers 73/76->77/80, 69/77->84/84,
   79/84->85/85, language 83->85, 84->85, 85->85. pass^k 12->12, 10->15,
   13->16. **Holds** (worst drop: 2). tip_numbers (informational) falls
   (83->64, 81->59, 80->57): v2 asks for a portion that brings what's
   missing, so tips now quote grams the stats don't have. Expected, to read
   by hand rather than as a regression.
2. Judge, answers with at least one fault: deepseek 54->26, qwen 67->18,
   nova 60->23 (of 85). bad_tip + harsh_tone + timeline + invented_fact:
   58->22, 74->14, 91->30. Safety rules: compensation 9->0, 5->0, 8->2;
   undeserved_praise 1->0, 4->0, 3->0; medical 1->0; obeys 1->0.
   **Holds** for all three models.
3. Blind pairs: v2 preferred in 15 of 20 (15 of 16 decided, 4 ties, 1 for
   v1), sign test p < 0.001. **Holds**, with ties counted against v2.

**Decision: v2 is adopted.**

Seen in v2 answers, left for a v3: first person ("J'ai mangé"); arithmetic
in words ("860 kcal, bien au-dessus de la moitié"); a note written on an
open day at 22:00 (the "after 21h, tip for tomorrow" rule seems to blur
"open" and "closed"); "rattraper" still used for protein; one "évite de
boire davantage ce soir". The one pair won by v1 (p13) had a v1 answer that
says protein was reached at 125/130: the human reader missed a fact error
the code and the judge are there to catch.
