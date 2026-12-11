import hashlib
from pathlib import Path

from backend.app.intelligence.persistent_evidence import PersistentEvidenceStore


def analyzer_fingerprint(source_root=None):
    root = (
        Path(__file__).resolve().parent
        if source_root is None
        else Path(source_root).resolve()
    )

    files = sorted(root.glob("*.py"))

    if not files:
        raise ValueError("Analyzer source unavailable")

    identities = [
        (
            path.name,
            hashlib.sha256(path.read_bytes()).hexdigest(),
        )
        for path in files
    ]

    return PersistentEvidenceStore.make_key(
        "quantci-analyzer-fingerprint-v1",
        identities,
    )
