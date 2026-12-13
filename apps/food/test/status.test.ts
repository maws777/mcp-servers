import { describe, expect, it } from "vitest";
import { dayStatus } from "../src/summary/status";

const T = { kcal: 1900, protein_g: 130 };

describe("dayStatus", () => {
  it("uses the ±10 % band for kcal", () => {
    expect(dayStatus({ kcal: 1940, protein_g: 0 }, T, true).kcal).toBe("dans l'objectif"); // 40 over
    expect(dayStatus({ kcal: 1710, protein_g: 0 }, T, true).kcal).toBe("dans l'objectif"); // 10 % under
    expect(dayStatus({ kcal: 2100, protein_g: 0 }, T, true).kcal).toBe("au-dessus");
    expect(dayStatus({ kcal: 900, protein_g: 0 }, T, true).kcal).toBe("en dessous");
  });

  it("says 'en cours' for a low total while the day is open, but 'au-dessus' still applies", () => {
    expect(dayStatus({ kcal: 1040, protein_g: 0 }, T, false).kcal).toBe("en cours");
    expect(dayStatus({ kcal: 2350, protein_g: 0 }, T, false).kcal).toBe("au-dessus");
  });

  it("protein is reached at the target, not above it", () => {
    expect(dayStatus({ kcal: 0, protein_g: 130 }, T, true).proteines).toBe("atteint");
    expect(dayStatus({ kcal: 0, protein_g: 87 }, T, false).proteines).toBe("pas atteint");
  });

  it("says nothing without targets", () => {
    expect(dayStatus({ kcal: 1600, protein_g: 125 }, null, true)).toEqual({ kcal: null, proteines: null });
    expect(dayStatus({ kcal: 1600, protein_g: 125 }, { protein_g: 130 }, true).kcal).toBeNull();
  });
});
