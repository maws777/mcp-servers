// When a day counts as "on target": one definition shared by the trends, the
// dashboard and the summary, so they can't disagree on what "dans l'objectif"
// means.

/** kcal within ±10 % of the target. */
export const kcalOnTarget = (kcal: number, target: number) => Math.abs(kcal - target) <= 0.1 * target;

/** Protein at least the target. */
export const proteinReached = (protein: number, target: number) => protein >= target;
