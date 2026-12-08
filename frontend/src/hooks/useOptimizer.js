import { useEffect, useRef, useState } from "react";
import { requestJson } from "../lib/api";
import { budgetFor, sumDurations, validateCandidates } from "../lib/optimizer";
import { exampleCandidates } from "../lib/presentationExamples";

export default function useOptimizer() {
  const [mode, setMode] = useState("manual");
  const [csvName, setCsvName] = useState("");
  const [candidates, setCandidates] = useState([]);
  const [budgetPercent, setBudgetPercent] = useState(25);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const pending = useRef(null);
  useEffect(
    () => () => {
      pending.current?.abort();
      pending.current = null;
    },
    [],
  );
  const totalDuration = sumDurations(candidates);
  const budgetSeconds = budgetFor(totalDuration, budgetPercent);

  function reset() {
    pending.current?.abort();
    pending.current = null;
    setBusy("");
    setResult(null);
    setError("");
  }
  function changeMode(next) {
    reset();
    setMode(next);
    setCandidates([]);
  }
  function changeBudget(value) {
    reset();
    setBudgetPercent(value);
  }
  function addCandidate() {
    reset();
    setCandidates((current) => [
      ...current,
      {
        test_id: "",
        risk_score: "",
        estimated_duration: "",
        key: crypto.randomUUID(),
      },
    ]);
  }
  function removeCandidate(key) {
    reset();
    setCandidates((current) =>
      current.filter((candidate) => candidate.key !== key),
    );
  }
  function updateCandidate(key, field, value) {
    reset();
    setCandidates((current) =>
      current.map((candidate) =>
        candidate.key === key ? { ...candidate, [field]: value } : candidate,
      ),
    );
  }
  async function run(label, task, apply) {
    reset();
    const controller = new AbortController();
    pending.current = controller;
    setBusy(label);
    try {
      const data = await task(controller.signal);
      if (pending.current === controller) apply(data);
    } catch (failure) {
      if (pending.current === controller && !controller.signal.aborted)
        setError(failure.message);
    } finally {
      if (pending.current === controller) {
        pending.current = null;
        setBusy("");
      }
    }
  }
  async function optimize() {
    let normalized;
    try {
      normalized = validateCandidates(candidates, false);
    } catch (failure) {
      setError(failure.message);
      return;
    }
    if (!Number.isFinite(budgetSeconds)) {
      setError(
        "The total duration is too large. Reduce the duration estimates.",
      );
      return;
    }
    await run(
      "optimize",
      (signal) =>
        requestJson("/api/optimization/select", {
          signal,
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            budget_seconds: budgetSeconds,
            candidates: normalized,
          }),
        }),
      setResult,
    );
  }
  function loadCsv(project) {
    reset();
    setMode("csv");
    setCsvName(project.name);
    setCandidates(
      project.candidates.map((candidate) => ({
        ...candidate,
        key: crypto.randomUUID(),
      })),
    );
  }
  return {
    mode,
    csvName,
    candidates,
    budgetPercent,
    budgetSeconds,
    totalDuration,
    result,
    busy,
    error,
    changeMode,
    changeBudget,
    addCandidate,
    removeCandidate,
    updateCandidate,
    loadCsv,
    optimize,
    loadExample: () => {
      reset();
      setMode("example");
      setCsvName("");
      setBudgetPercent(50);
      setCandidates(
        exampleCandidates.map((item) => ({
          ...item,
          key: crypto.randomUUID(),
        })),
      );
    },
  };
}
