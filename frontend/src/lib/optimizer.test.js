import { describe, expect, it } from "vitest";
import { budgetFor, sumDurations, validateCandidates } from "./optimizer";

describe("candidate budgets", () => {
  it("preserves fractional seconds and the full budget", () => {
    const total = sumDurations([
      { estimated_duration: 0.02 },
      { estimated_duration: 0.03 },
    ]);
    expect(budgetFor(total, 10)).toBeCloseTo(0.005, 15);
    expect(budgetFor(total, 100)).toBe(total);
  });
  it("retains small durations when adding large durations", () => {
    expect(
      sumDurations([
        { estimated_duration: 1e16 },
        { estimated_duration: 1 },
        { estimated_duration: 1 },
      ]),
    ).toBe(10000000000000002);
  });
  it("normalizes names and rejects duplicate trimmed identifiers", () => {
    const candidate = {
      test_id: " test ",
      risk_score: "0.2",
      estimated_duration: "0.05",
    };
    expect(validateCandidates([candidate], false)).toEqual([
      { test_id: "test", risk_score: 0.2, estimated_duration: 0.05 },
    ]);
    expect(() =>
      validateCandidates([candidate, { ...candidate, test_id: "test" }], false),
    ).toThrow("unique");
  });
  it.each([0, -1, NaN, Infinity, ""])(
    "rejects invalid duration %s",
    (duration) => {
      expect(() =>
        validateCandidates(
          [{ test_id: "test", risk_score: 1, estimated_duration: duration }],
          false,
        ),
      ).toThrow("positive");
    },
  );
  it.each([-1, 2, NaN, Infinity, ""])("rejects invalid risk %s", (risk) => {
    expect(() =>
      validateCandidates(
        [{ test_id: "test", risk_score: risk, estimated_duration: 1 }],
        false,
      ),
    ).toThrow("between");
  });
  it("does not send user-supplied risk to the historical endpoint", () => {
    expect(
      validateCandidates(
        [{ test_id: "a", risk_score: "bad", estimated_duration: 1 }],
        true,
      ),
    ).toEqual([{ test_id: "a", estimated_duration: 1 }]);
  });
});
