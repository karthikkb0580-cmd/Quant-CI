import itertools
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from src.optimization.greedy import solve_greedy
from src.optimization.objective import OptimizationProblem, is_feasible, objective_value
from src.optimization.ortools_solver import solve_ortools
from src.quantum import qaoa_solver
from src.quantum.ising import qubo_to_ising


def main() -> None:
    problem = OptimizationProblem(
        ["A", "B"], np.array([0.9, 0.7]), np.array([2, 3]), np.zeros((2, 2)), 3, 0
    )
    exact = max(
        objective_value(problem, np.array(bits))
        for bits in itertools.product((0, 1), repeat=2)
        if is_feasible(problem, np.array(bits))
    )
    _, greedy, _ = solve_greedy(problem)
    _, classical = solve_ortools(problem, time_limit=5, workers=1)
    durations = np.array([2, 3, 1, 2])
    matrix = np.zeros((4, 4))
    for i in range(4):
        matrix[i, i] = 2 * (durations[i] ** 2 - 6 * durations[i]) - (
            problem.risks[i] if i < 2 else 0
        )
        for j in range(i + 1, 4):
            matrix[i, j] = 4 * durations[i] * durations[j]
    ising = qubo_to_ising(matrix, 18)
    operator, _ = qaoa_solver.normalize_hamiltonian(ising.operator)
    qaoa_solver.QAOA_MAX_ITERATIONS = 20
    qaoa_solver.QAOA_SHOTS = 512
    qaoa_solver.QAOA_REPS = 1
    qaoa_solver.QAOA_INITIAL_POINT = [0.4, 0.8]
    qaoa_solver.RANDOM_SEED = 42
    backend = qaoa_solver.create_backend()
    result, history, optimize_seconds = qaoa_solver.optimize_hamiltonian(
        operator, backend
    )
    counts, _, sample_seconds = qaoa_solver.sample_optimized_circuit(result, backend)
    feasible = []
    for bitstring, count in counts.items():
        bits = np.array([int(value) for value in bitstring[::-1]])
        if is_feasible(problem, bits[:2]):
            feasible.append((objective_value(problem, bits[:2]), count))
    report = {
        "recorded_at": datetime.now(UTC).isoformat(),
        "purpose": "Small deterministic compatibility experiment, not a scalability or quantum advantage benchmark",
        "candidate_tests": 2,
        "qubo_variables": 4,
        "seed": 42,
        "shots": 512,
        "budget_seconds": 3,
        "exact_objective": exact,
        "greedy": greedy,
        "ortools": classical,
        "qaoa": {
            "best_feasible_objective": max(
                (value for value, _ in feasible), default=None
            ),
            "feasible_sample_fraction": sum(count for _, count in feasible) / 512,
            "optimization_seconds": optimize_seconds,
            "sampling_seconds": sample_seconds,
            "optimizer_evaluations": len(history),
            "counts": counts,
        },
        "quantum_advantage_established": False,
    }
    output = Path("results/validation/continuous_research_smoke.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
