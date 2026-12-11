import json
import sys
from dataclasses import asdict
from pathlib import Path

from backend.app.intelligence.change_classifier import classify_commit
from backend.app.intelligence.commit_dependency_graph import (
    DependencyGraphCache,
    build_commit_dependency_graph,
)
from backend.app.intelligence.commit_diff import CommitDiffError, run_git
from backend.app.intelligence.commit_semantics import analyze_commit_semantics
from backend.app.intelligence.core_discovery import CoreInventoryCache, discover_core
from backend.app.intelligence.git_blob_store import GitBlobStore
from backend.app.intelligence.transitive_impact import assess_transitive_core_impact


def analyze_checkout(
    root,
    base_sha,
    head_sha,
    *,
    core_cache=None,
    dependency_cache=None,
    prefetch_blobs=True,
):
    if (
        run_git(root, "rev-parse", "--verify", "HEAD").decode("ascii").strip()
        != head_sha
    ):
        raise CommitDiffError("Checkout does not match the requested commit")

    blobs = GitBlobStore(root)
    if prefetch_blobs:
        blobs.prefetch_commits(base_sha, head_sha)

    classification = classify_commit(
        analyze_commit_semantics(
            root,
            base_sha,
            head_sha,
            blob_store=blobs,
        )
    )
    imports = (
        DependencyGraphCache(root) if dependency_cache is None else dependency_cache
    )
    inventory = CoreInventoryCache(root) if core_cache is None else core_cache
    impact = assess_transitive_core_impact(
        classification,
        build_commit_dependency_graph(root, base_sha, cache=imports, blob_store=blobs),
        build_commit_dependency_graph(root, head_sha, cache=imports, blob_store=blobs),
        discover_core(root, base_sha, cache=inventory, blob_store=blobs),
        discover_core(root, head_sha, cache=inventory, blob_store=blobs),
    )
    examples = {}
    for path in impact.evidence:
        examples.setdefault((path.snapshot, path.dependency_distance == 0), path)
    return {
        "base_sha": impact.base_sha,
        "head_sha": impact.head_sha,
        "analyzer_version": impact.analyzer_version,
        "state": impact.state,
        "reasons": impact.reasons,
        "direct_core_count": len(impact.direct_core_paths),
        "indirect_core_count": len(impact.indirect_core_paths),
        "evidence": [asdict(path) for path in examples.values()],
    }


if __name__ == "__main__":
    print(json.dumps(analyze_checkout(Path.cwd(), *sys.argv[1:])))
