export function sumDurations(candidates) {
  let sum = 0;
  let correction = 0;
  for (const candidate of candidates) {
    const value = Number(candidate.estimated_duration || 0);
    const next = sum + value;
    correction +=
      Math.abs(sum) >= Math.abs(value)
        ? sum - next + value
        : value - next + sum;
    sum = next;
  }
  return sum + correction;
}

export function budgetFor(total, percent) {
  return percent === 100 ? total : total * (percent / 100);
}

export function validateCandidates(candidates, historical) {
  if (!candidates.length)
    throw new Error(
      "Load historical tests or add a manual test before optimizing.",
    );
  const normalized = candidates.map((candidate) => ({
    ...candidate,
    test_id: candidate.test_id.trim(),
  }));
  if (normalized.some((candidate) => !candidate.test_id))
    throw new Error("Every test needs an identifier.");
  if (
    new Set(normalized.map((candidate) => candidate.test_id)).size !==
    normalized.length
  )
    throw new Error("Test identifiers must be unique.");
  if (
    normalized.some(
      (candidate) =>
        !Number.isFinite(Number(candidate.estimated_duration)) ||
        Number(candidate.estimated_duration) <= 0,
    )
  )
    throw new Error("Every duration must be a positive number.");
  if (
    !historical &&
    normalized.some(
      (candidate) =>
        candidate.risk_score === "" ||
        !Number.isFinite(Number(candidate.risk_score)) ||
        Number(candidate.risk_score) < 0 ||
        Number(candidate.risk_score) > 1,
    )
  )
    throw new Error("Risk scores must be between 0 and 1.");
  return normalized.map((candidate) => ({
    test_id: candidate.test_id,
    estimated_duration: Number(candidate.estimated_duration),
    ...(historical ? {} : { risk_score: Number(candidate.risk_score) }),
  }));
}

export function seconds(value) {
  if (value > 0 && value < 0.0001) return value.toExponential(2);
  return new Intl.NumberFormat("en-US", { maximumFractionDigits: 4 }).format(
    value,
  );
}
