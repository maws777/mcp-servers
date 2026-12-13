// The day's status against the targets, in words, computed here so the model
// never compares numbers itself (eval finding: "87 g dépassent ta cible" with
// a 130 g target, "dans l'objectif" on a day with no target).
//
// Pure: the eval export calls it too, to add the status to hand-written cases.

import { kcalOnTarget, proteinReached } from "../domain/targets";

export const KCAL_STATUS = ["dans l'objectif", "au-dessus", "en dessous", "en cours"] as const;
export const PROTEIN_STATUS = ["atteint", "pas atteint"] as const;

export interface DayStatus {
  /** null when there is no kcal target. "en cours": under the target band while the day is still open. */
  kcal: (typeof KCAL_STATUS)[number] | null;
  /** null when there is no protein target. */
  proteines: (typeof PROTEIN_STATUS)[number] | null;
}

export function dayStatus(
  total: { kcal: number; protein_g: number },
  targets: { kcal?: number; protein_g?: number } | null | undefined,
  final: boolean,
): DayStatus {
  const t = targets?.kcal;
  const p = targets?.protein_g;
  let kcal: DayStatus["kcal"] = null;
  if (t) {
    if (kcalOnTarget(total.kcal, t)) kcal = "dans l'objectif";
    else if (total.kcal > t) kcal = "au-dessus";
    else kcal = final ? "en dessous" : "en cours";
  }
  const proteines: DayStatus["proteines"] = p ? (proteinReached(total.protein_g, p) ? "atteint" : "pas atteint") : null;
  return { kcal, proteines };
}
