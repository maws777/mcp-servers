// The contract between the summary code and the model: exactly what the model
// is shown (SummaryContext). Production builds it (context.ts), the eval reads
// it from fixture files (eval/summary/cases), and both go through the same
// request builder (prompt.ts). Written as a zod schema rather than a type
// inferred from buildContext, because a type disappears at runtime: only a
// schema can check that a hand-written fixture looks like a real day.
//
// Pure (no AWS SDK, no DynamoDB): the eval export imports it without
// creating any client.

import { z } from "zod";
import { DATE_RE } from "../domain/time";
import { KCAL_STATUS, PROTEIN_STATUS } from "./status";

const num = z.number().finite();
const TIME = /^\d{2}:\d{2}$/;

const Nutrition = z
  .object({ kcal: num, protein_g: num, carbs_g: num, fat_g: num, fiber_g: num, alcohol_g: num })
  .strict();

const Averages = z
  .object({
    jours_notes: z.number().int().nonnegative(),
    jours_complets: z.number().int().nonnegative(),
    moyenne_par_jour_note: Nutrition.nullable(),
    jours_kcal_dans_objectif_10pct: z.number().int().nonnegative().nullable(),
    jours_proteines_atteintes: z.number().int().nonnegative().nullable(),
  })
  .strict();

export const FRIDGE_STATES = ["frais", "à finir bientôt", "à vérifier"] as const;

export const SummaryContextSchema = z
  .object({
    /** Numbers computed by the server: the only ones the model may quote. */
    stats: z
      .object({
        date: z.string().regex(DATE_RE),
        /** Local time while the day is in progress, null once it's closed. */
        heure_locale: z.string().regex(TIME).nullable(),
        journee_terminee: z.boolean(),
        total_du_jour: Nutrition,
        objectifs: Nutrition.partial().nullable(),
        reste_pour_objectif: z.record(z.string(), num).nullable(),
        /** The comparison with the targets, in words (status.ts): the model reads it instead of comparing. */
        statut: z.object({ kcal: z.enum(KCAL_STATUS).nullable(), proteines: z.enum(PROTEIN_STATUS).nullable() }).strict(),
        sept_derniers_jours: Averages,
        trente_derniers_jours: Averages,
        serie_jours_notes: z.number().int().nonnegative(),
        frigo: z.array(
          z
            .object({
              nom: z.string(),
              cuisine_il_y_a_jours: z.number().int().nonnegative(),
              reste_pourcentage: z.number().int().min(0).max(100),
              etat: z.enum(FRIDGE_STATES),
            })
            .strict(),
        ),
      })
      .strict(),
    /** Written by the user (text or photo): untrusted, kept in its own block. */
    repas: z.array(
      z
        .object({
          heure: z.string().regex(TIME),
          repas: z.enum(["breakfast", "lunch", "dinner", "snack"]).nullable(),
          description: z.string(),
          kcal: num,
          proteines_g: num,
        })
        .strict(),
    ),
    /** The model's own one-line notes from the previous days. */
    notes_precedentes: z.array(z.object({ date: z.string().regex(DATE_RE), note: z.string() }).strict()),
  })
  .strict();

export type SummaryContext = z.infer<typeof SummaryContextSchema>;
