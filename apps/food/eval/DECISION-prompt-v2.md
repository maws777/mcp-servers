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

- Models: deepseek.v3.2 (production), eu.amazon.nova-2-lite-v1:0,
  qwen.qwen3-235b-a22b-2507-v1:0. 17 cases x 5 runs each.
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
