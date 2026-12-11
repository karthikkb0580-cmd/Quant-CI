import argparse
import hashlib
import json
import secrets
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from backend.app.intelligence import (
    commit_dependency_graph,
    core_discovery,
)
from integrations.quantci_ci.core_impact import analyze_checkout
from integrations.quantci_ci.trusted_checkout import analyze_cached_checkout


def peak_memory():
    if sys.platform == "win32":
        import psutil

        return psutil.Process().memory_info().peak_wset

    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss

    return peak if sys.platform == "darwin" else peak * 1024


def measure(root, base, head, mode, directory, key_file, *, lazy_blobs=False):
    counts = {
        "git_processes": 0,
        "core_inspections": 0,
        "dependency_parses": 0,
    }

    spawn = subprocess.Popen
    inspect_core = core_discovery.inspect_python
    parse_dependency = commit_dependency_graph.parse_source

    def count_git(command, *args, **kwargs):
        process = spawn(command, *args, **kwargs)

        if isinstance(command, (list, tuple)) and command[0] == "git":
            counts["git_processes"] += 1

        return process

    def count_core(*args, **kwargs):
        counts["core_inspections"] += 1

        return inspect_core(*args, **kwargs)

    def count_dependency(*args, **kwargs):
        counts["dependency_parses"] += 1

        return parse_dependency(*args, **kwargs)

    with (
        patch.object(subprocess, "Popen", count_git),
        patch.object(
            core_discovery,
            "inspect_python",
            count_core,
        ),
        patch.object(
            commit_dependency_graph,
            "parse_source",
            count_dependency,
        ),
    ):
        started = time.perf_counter()
        cpu_started = time.process_time()

        if mode == "baseline":
            result = {
                "report": analyze_checkout(root, base, head),
                "cache": {"enabled": False},
            }
        else:
            result = analyze_cached_checkout(
                root,
                base,
                head,
                cache_directory=directory,
                secret=key_file.read_bytes(),
                lazy_blobs=lazy_blobs,
            )

        elapsed = time.perf_counter() - started
        cpu_elapsed = time.process_time() - cpu_started

    evidence = json.dumps(
        result["report"],
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")

    return {
        "mode": mode,
        "seconds": round(elapsed, 6),
        "python_cpu_seconds": round(cpu_elapsed, 6),
        "peak_memory_bytes": peak_memory(),
        **counts,
        "total_analysis_calls": (
            counts["core_inspections"] + counts["dependency_parses"]
        ),
        "impact_state": result["report"]["state"],
        "evidence_sha256": hashlib.sha256(evidence).hexdigest(),
        "cache": result["cache"],
    }


def run_sample(root, base, head, mode, directory, key_file, *, lazy_blobs=False):
    output = subprocess.check_output(
        [
            sys.executable,
            "-m",
            "scripts.validation.benchmark_persistent_checkout",
            str(root),
            base,
            head,
            "--mode",
            mode,
            "--cache-directory",
            str(directory),
            "--key-file",
            str(key_file),
            *(["--lazy-blobs"] if lazy_blobs else []),
        ],
        text=True,
        timeout=300,
    )

    result = json.loads(output)

    if result["mode"] != mode:
        raise RuntimeError("Benchmark mode mismatch")

    if result["git_processes"] < 1:
        raise RuntimeError("Git process measurement unavailable")

    return result


def summarize(samples):
    metrics = (
        "seconds",
        "python_cpu_seconds",
        "peak_memory_bytes",
        "git_processes",
        "core_inspections",
        "dependency_parses",
        "total_analysis_calls",
    )

    summary = {}

    for mode in ("baseline", "cold", "warm"):
        selected = [sample for sample in samples if sample["mode"] == mode]

        summary[mode] = {
            metric: statistics.median(sample[metric] for sample in selected)
            for metric in metrics
        }

        summary[mode]["samples"] = len(selected)

    return summary


def reduction(before, after):
    if before <= 0:
        return None

    return round((1 - after / before) * 100, 2)


def benchmark(root, base, head, rounds, *, lazy_blobs=False):
    samples = []

    with tempfile.TemporaryDirectory(
        prefix="quantci-persistent-benchmark-",
    ) as temporary:
        directory = Path(temporary)
        key_file = directory / "benchmark.key"

        key_file.write_bytes(secrets.token_bytes(32))

        for index in range(rounds):
            cache_directory = directory / f"round-{index}"

            order = (
                ("baseline", "cold", "warm")
                if index % 2 == 0
                else ("cold", "warm", "baseline")
            )

            for mode in order:
                sample = run_sample(
                    root,
                    base,
                    head,
                    mode,
                    cache_directory,
                    key_file,
                    lazy_blobs=lazy_blobs,
                )

                sample["round"] = index + 1

                samples.append(sample)

                print(
                    f"Round {index + 1}: {mode} {sample['seconds']:.3f}s",
                    file=sys.stderr,
                    flush=True,
                )

                if mode in {"cold", "warm"}:
                    cache = sample["cache"]

                    if not cache["enabled"]:
                        raise RuntimeError("Persistent cache unavailable")

                    for name in ("core", "dependency"):
                        if not cache[name]["saved"]:
                            raise RuntimeError(f"{name} cache persistence failed")

                        hits = cache[name]["persistent_hits"]

                        if mode == "cold" and hits != 0:
                            raise RuntimeError(
                                "Cold cache unexpectedly restored evidence"
                            )

                        if mode == "warm" and hits <= 0:
                            raise RuntimeError(f"No warm {name} cache hits")

    digests = {sample["evidence_sha256"] for sample in samples}

    if len(digests) != 1:
        raise RuntimeError("Analysis report parity failed")

    summary = summarize(samples)

    baseline = summary["baseline"]
    cold = summary["cold"]
    warm = summary["warm"]

    return {
        "rounds": rounds,
        "lazy_blobs": lazy_blobs,
        "evidence_parity": True,
        "evidence_sha256": next(iter(digests)),
        "summary": summary,
        "improvements": {
            "warm_time_reduction_percent": reduction(
                baseline["seconds"],
                warm["seconds"],
            ),
            "cold_overhead_percent": round(
                (cold["seconds"] / baseline["seconds"] - 1) * 100, 2
            ),
            "warm_python_cpu_reduction_percent": reduction(
                baseline["python_cpu_seconds"],
                warm["python_cpu_seconds"],
            ),
            "warm_core_inspection_reduction_percent": reduction(
                baseline["core_inspections"],
                warm["core_inspections"],
            ),
            "warm_dependency_parse_reduction_percent": reduction(
                baseline["dependency_parses"],
                warm["dependency_parses"],
            ),
            "warm_total_analysis_reduction_percent": reduction(
                baseline["total_analysis_calls"],
                warm["total_analysis_calls"],
            ),
            "warm_git_process_reduction_percent": reduction(
                baseline["git_processes"],
                warm["git_processes"],
            ),
            "warm_memory_change_percent": reduction(
                baseline["peak_memory_bytes"],
                warm["peak_memory_bytes"],
            ),
        },
        "samples": samples,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("root", type=Path)
    parser.add_argument("base")
    parser.add_argument("head")
    parser.add_argument("--rounds", type=int, default=3)

    parser.add_argument(
        "--mode",
        choices=("baseline", "cold", "warm"),
    )

    parser.add_argument("--cache-directory", type=Path)
    parser.add_argument("--key-file", type=Path)

    parser.add_argument("--lazy-blobs", action="store_true")

    args = parser.parse_args()

    if args.mode:
        if args.cache_directory is None or args.key_file is None:
            parser.error("Sample cache configuration required")

        result = measure(
            args.root,
            args.base,
            args.head,
            args.mode,
            args.cache_directory,
            args.key_file,
            lazy_blobs=args.lazy_blobs,
        )
    else:
        if not 1 <= args.rounds <= 10:
            parser.error("Rounds must be between 1 and 10")

        result = benchmark(
            args.root.resolve(),
            args.base,
            args.head,
            args.rounds,
            lazy_blobs=args.lazy_blobs,
        )

    print(json.dumps(result, sort_keys=True, indent=None))


if __name__ == "__main__":
    main()
