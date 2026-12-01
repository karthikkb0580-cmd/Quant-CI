import { useEffect, useRef, useState } from "react";
import { requestJson } from "../lib/api";
import { budgetFor, sumDurations, validateCandidates } from "../lib/optimizer";

export default function useOptimizer(initialMode = "manual") {
  const [mode, setMode] = useState(initialMode);
  const [repository, setRepository] = useState("activemq");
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
  function changeRepository(next) {
    reset();
    setRepository(next);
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
  async function loadHistory(selectedRepository = repository) {
    setMode("historical");
    setRepository(selectedRepository);
    setCandidates([]);
    await run(
      "history",
      (signal) =>
        requestJson(
          `/api/optimization/historical-tests?repository=${encodeURIComponent(selectedRepository)}&limit=50`,
          { signal },
        ),
      (data) => {
        if (!data.tests?.length) {
          setError(
            "No historical training tests were found for this repository.",
          );
          return;
        }
        setCandidates(
          data.tests.map((candidate) => ({
            ...candidate,
            key: crypto.randomUUID(),
          })),
        );
      },
    );
  }
  async function optimize() {
    let normalized;
    try {
      normalized = validateCandidates(candidates, mode === "historical");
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
    const historical = mode === "historical";
    await run(
      "optimize",
      (signal) =>
        requestJson(
          historical
            ? "/api/optimization/select-from-history"
            : "/api/optimization/select",
          {
            signal,
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              budget_seconds: budgetSeconds,
              candidates: normalized,
              ...(historical ? { repository } : {}),
            }),
          },
        ),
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
    repository,
    csvName,
    candidates,
    budgetPercent,
    budgetSeconds,
    totalDuration,
    result,
    busy,
    error,
    changeMode,
    changeRepository,
    changeBudget,
    addCandidate,
    removeCandidate,
    updateCandidate,
    loadHistory,
    loadCsv,
    optimize,
  };
}
