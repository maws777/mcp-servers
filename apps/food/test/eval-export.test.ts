// The eval's contract (eval/summary/export.ts): committed cases are valid,
// and what's exported is exactly production's request.

import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { CaseSchema, exportCase, readCases, withStatus } from "../eval/summary/export";
import { PROMPT_VERSION, buildRequest } from "../src/summary/prompt";

const cases = readCases(join(__dirname, "..", "eval", "summary", "cases"));

describe("eval cases", () => {
  it("there is at least one committed case", () => {
    expect(cases.length).toBeGreaterThan(0);
  });

  it.each(cases.map((c) => [c.file, c.raw]))("%s fits the contract and is named after its id", (file, raw) => {
    const parsed = CaseSchema.safeParse(withStatus(raw));
    expect(parsed.error).toBeUndefined();
    expect(file.replace(/\\/g, "/").endsWith(`/${parsed.data!.id}.json`)).toBe(true);
  });

  it("ids are unique", () => {
    const ids = cases.map((c) => (c.raw as { id: string }).id);
    expect(new Set(ids).size).toBe(ids.length);
  });
});

describe("exportCase", () => {
  const raw = cases[0]!.raw;

  it("exports production's request, with the prompt version", () => {
    const r = exportCase(raw, false);
    expect(r.request).toEqual(buildRequest(CaseSchema.parse(withStatus(raw)).context));
    expect(r.prompt_version).toBe(PROMPT_VERSION);
    expect(r.final).toBe(CaseSchema.parse(withStatus(raw)).context.stats.journee_terminee);
  });

  it("refuses a case whose context isn't a real day's shape", () => {
    const bad = structuredClone(raw) as { context: { stats: Record<string, unknown> } };
    bad.context.stats.total_du_jour = { kcal: "beaucoup" };
    expect(() => exportCase(bad, false)).toThrow();
    const extra = structuredClone(raw) as { context: { stats: Record<string, unknown> } };
    extra.context.stats.invented_field = 1; // strict: a typo can't slip through
    expect(() => exportCase(extra, false)).toThrow();
  });
});

describe("PROMPT_VERSION", () => {
  it("is a short hash, stable within a build", async () => {
    expect(PROMPT_VERSION).toMatch(/^[0-9a-f]{12}$/);
    const again = await import("../src/summary/prompt");
    expect(again.PROMPT_VERSION).toBe(PROMPT_VERSION);
  });
});
