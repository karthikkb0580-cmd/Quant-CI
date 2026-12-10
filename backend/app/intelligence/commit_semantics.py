from dataclasses import dataclass
from functools import partial
from pathlib import Path

from backend.app.intelligence.commit_diff import (
    SHA_PATTERN,
    ChangedFile,
    CommitDiffError,
    acquire_commit_diff,
    run_git,
)
from backend.app.intelligence.semantic_diff import (
    MAX_SOURCE_BYTES,
    SemanticDiff,
    compare_python,
)

MAX_TOTAL_SOURCE_BYTES = 4_000_000
MAX_PYTHON_FILES = 100

REGULAR_FILE_MODES = {
    "100644",
    "100755",
}


@dataclass(frozen=True)
class FileSemanticResult:
    change: ChangedFile
    status: str
    semantic: SemanticDiff | None
    reason: str | None


@dataclass(frozen=True)
class CommitSemanticResult:
    base_sha: str
    head_sha: str
    complete: bool
    files: tuple[FileSemanticResult, ...]


def read_blob(root, blob, mode, remaining_budget, *, blob_store=None):
    if not SHA_PATTERN.fullmatch(blob):
        raise CommitDiffError("Invalid blob identity")

    if mode == "000000":
        if set(blob) != {"0"}:
            raise CommitDiffError("Invalid absent blob")

        return None

    if mode not in REGULAR_FILE_MODES:
        raise CommitDiffError("Unsupported Git file mode")

    if blob_store is not None:
        content = blob_store.get(root, blob)

        if content is not None:
            if len(content) > MAX_SOURCE_BYTES or len(content) > remaining_budget:
                raise CommitDiffError("Source acquisition limit exceeded")

            return content

    if run_git(root, "cat-file", "-t", blob).strip() != b"blob":
        raise CommitDiffError("Unexpected Git object type")

    size = int(run_git(root, "cat-file", "-s", blob).strip())

    if size < 0 or size > MAX_SOURCE_BYTES or size > remaining_budget:
        raise CommitDiffError("Source acquisition limit exceeded")

    content = run_git(root, "cat-file", "blob", blob)

    if len(content) != size:
        raise CommitDiffError("Incomplete blob content")

    return content


def is_python_change(change):
    previous_path = change.previous_path or change.path

    return (change.previous_mode == "000000" or previous_path.endswith(".py")) and (
        change.current_mode == "000000" or change.path.endswith(".py")
    )


def analyze_commit_semantics(root, base_sha, head_sha, *, blob_store=None):
    root = Path(root).resolve()

    inventory = acquire_commit_diff(
        root,
        base_sha,
        head_sha,
    )

    reader = (
        read_blob if blob_store is None else partial(read_blob, blob_store=blob_store)
    )

    reports = []
    remaining_budget = MAX_TOTAL_SOURCE_BYTES
    analyzed_count = 0

    for change in inventory.changed_files:
        if not is_python_change(change):
            reports.append(
                FileSemanticResult(
                    change=change,
                    status="unsupported",
                    semantic=None,
                    reason="non_python_change",
                )
            )
            continue

        if analyzed_count >= MAX_PYTHON_FILES:
            reports.append(
                FileSemanticResult(
                    change=change,
                    status="incomplete",
                    semantic=None,
                    reason="file_analysis_limit",
                )
            )
            continue

        analyzed_count += 1

        try:
            before = reader(
                root,
                change.previous_blob,
                change.previous_mode,
                remaining_budget,
            )

            remaining_budget -= len(before or b"")

            after = reader(
                root,
                change.current_blob,
                change.current_mode,
                remaining_budget,
            )

            remaining_budget -= len(after or b"")

            semantic = compare_python(before, after)

        except CommitDiffError:
            reports.append(
                FileSemanticResult(
                    change=change,
                    status="incomplete",
                    semantic=None,
                    reason="source_acquisition_failed",
                )
            )
            continue

        except (
            SyntaxError,
            UnicodeError,
            ValueError,
            RecursionError,
            OverflowError,
        ):
            reports.append(
                FileSemanticResult(
                    change=change,
                    status="incomplete",
                    semantic=None,
                    reason="source_analysis_failed",
                )
            )
            continue

        reports.append(
            FileSemanticResult(
                change=change,
                status="analyzed",
                semantic=semantic,
                reason=None,
            )
        )

    return CommitSemanticResult(
        base_sha=inventory.base_sha,
        head_sha=inventory.head_sha,
        complete=all(item.status == "analyzed" for item in reports),
        files=tuple(reports),
    )
