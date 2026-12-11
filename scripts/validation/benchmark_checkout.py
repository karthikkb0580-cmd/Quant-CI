import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

from backend.app.intelligence import commit_semantics
from backend.app.intelligence.git_blob_store import GitBlobStore
from integrations.quantci_ci import core_impact


def measure(root, base, head, mode):
    import psutil

    store = GitBlobStore(root)
    git_calls = 0
    fallback_bytes = 0
    run_git = commit_semantics.run_git
    spawn = subprocess.Popen

    def count_git(command, *args, **kwargs):
        nonlocal git_calls
        child = spawn(command, *args, **kwargs)
        if command[0] == "git":
            git_calls += 1
        return child

    def count_bytes(root, *arguments):
        nonlocal fallback_bytes
        data = run_git(root, *arguments)
        if arguments[:2] == ("cat-file", "blob"):
            fallback_bytes += len(data)
        return data

    if mode == "legacy":
        store.prefetch_commits = lambda base, head: None
    with (
        patch.object(core_impact, "GitBlobStore", return_value=store),
        patch.object(commit_semantics, "run_git", count_bytes),
        patch.object(subprocess, "Popen", count_git),
    ):
        start = time.perf_counter()
        report = core_impact.analyze_checkout(root, base, head)
        elapsed = time.perf_counter() - start
    if git_calls < 1:
        raise RuntimeError("No Git process starts measured")
    if sys.platform == "win32":
        peak_bytes = psutil.Process().memory_info().peak_wset
    else:
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        peak_bytes = peak if sys.platform == "darwin" else peak * 1024
    return {
        "mode": mode,
        "seconds": round(elapsed, 3),
        "git_processes": git_calls,
        "source_bytes_read": store.total_bytes + fallback_bytes,
        "python_process_peak_bytes": peak_bytes,
        "store": store.statistics(),
        "evidence_sha256": hashlib.sha256(
            json.dumps(report, sort_keys=True).encode()
        ).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("base")
    parser.add_argument("head")
    parser.add_argument("--mode", choices=["legacy", "batched"])
    args = parser.parse_args()
    if args.mode:
        print(json.dumps(measure(args.root, args.base, args.head, args.mode)))
        return
    digests = set()
    for mode in ("legacy", "batched", "batched", "legacy"):
        output = subprocess.check_output(
            [sys.executable, "-m", __spec__.name, *sys.argv[1:], "--mode", mode],
            text=True,
        )
        result = json.loads(output)
        print(output.strip(), flush=True)
        digests.add(result["evidence_sha256"])
    if len(digests) != 1:
        raise SystemExit("Checkout evidence differs across runs")


if __name__ == "__main__":
    main()
