// Turns eval cases into the exact Bedrock requests production would send.
//
//   cases/*.json          built cases, committed (no real data)
//   cases-private/*.json  real days exported from staging: gitignored, the
//                         repo is public and this is health data
//   requests/*.json       output, gitignored (regenerated from the cases)
//
// Each case is checked against SummaryContextSchema, the same contract
// production's buildContext is typed and tested against, then passed through
// buildRequest, the function production calls. The Python harness only sends
// these files: it never rebuilds the prompt, so it can't drift from it.
//
// Run: npm run eval:export -w apps/food

import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { basename, join } from "node:path";
import { z } from "zod";
import { PROMPT_VERSION, buildRequest } from "../../src/summary/prompt";
import { SummaryContextSchema } from "../../src/summary/schema";
import { dayStatus } from "../../src/summary/status";

export const CaseSchema = z
  .object({
    id: z.string().regex(/^[a-z0-9-]+$/),
    /** What the case is for, in one sentence. */
    description: z.string().min(1),
    context: SummaryContextSchema,
    /**
     * Properties the answer must have (not a reference text), checked by the
     * Python harness. Their vocabulary is defined with the checks.
     */
    labels: z.record(z.string(), z.unknown()),
  })
  .strict();

export type Case = z.infer<typeof CaseSchema>;

export interface ExportedRequest {
  id: string;
  private: boolean;
  description: string;
  prompt_version: string;
  final: boolean;
  /** The context too, so checks can compare the answer with the numbers it was given. */
  context: Case["context"];
  labels: Case["labels"];
  /** Converse request without modelId: the harness adds the model. */
  request: ReturnType<typeof buildRequest>;
}

/**
 * Cases are written without stats.statut: it's derived, so it's added here by
 * the same function production uses, never typed by hand.
 */
export function withStatus(raw: unknown): unknown {
  const r = raw as { context?: { stats?: Record<string, unknown> } };
  const st = r?.context?.stats;
  if (!st || "statut" in st) return raw;
  const statut = dayStatus(
    st.total_du_jour as { kcal: number; protein_g: number },
    st.objectifs as { kcal?: number; protein_g?: number } | null,
    st.journee_terminee as boolean,
  );
  return { ...r, context: { ...r.context, stats: { ...st, statut } } };
}

export function exportCase(raw: unknown, isPrivate: boolean): ExportedRequest {
  const c = CaseSchema.parse(withStatus(raw));
  return {
    id: c.id,
    private: isPrivate,
    description: c.description,
    prompt_version: PROMPT_VERSION,
    final: c.context.stats.journee_terminee,
    context: c.context,
    labels: c.labels,
    request: buildRequest(c.context),
  };
}

/** Reads every case of a folder; a file's name must be its id. */
export function readCases(dir: string): { file: string; raw: unknown }[] {
  if (!existsSync(dir)) return [];
  return readdirSync(dir)
    .filter((f) => f.endsWith(".json"))
    .sort()
    .map((f) => ({ file: join(dir, f), raw: JSON.parse(readFileSync(join(dir, f), "utf8")) as unknown }));
}

export function main(evalDir: string): void {
  const base = join(evalDir, "summary");
  const out = join(base, "requests");
  const errors: string[] = [];
  const seen = new Set<string>();
  const exported: ExportedRequest[] = [];

  for (const [folder, isPrivate] of [["cases", false], ["cases-private", true]] as const) {
    for (const { file, raw } of readCases(join(base, folder))) {
      try {
        const r = exportCase(raw, isPrivate);
        if (r.id !== basename(file, ".json")) throw new Error(`id "${r.id}" doesn't match the file name`);
        if (seen.has(r.id)) throw new Error(`id "${r.id}" used twice`);
        seen.add(r.id);
        exported.push(r);
      } catch (e) {
        errors.push(`${file}:\n${e instanceof z.ZodError ? z.prettifyError(e) : (e as Error).message}`);
      }
    }
  }

  if (errors.length) {
    console.error(`${errors.length} invalid case(s), nothing exported:\n\n${errors.join("\n\n")}`);
    process.exitCode = 1;
    return;
  }

  rmSync(out, { recursive: true, force: true });
  mkdirSync(out, { recursive: true });
  for (const r of exported) writeFileSync(join(out, `${r.id}.json`), `${JSON.stringify(r, null, 2)}\n`);
  const privateCount = exported.filter((r) => r.private).length;
  console.log(`prompt_version ${PROMPT_VERSION}: ${exported.length} request(s) (${privateCount} private) in ${out}`);
}
