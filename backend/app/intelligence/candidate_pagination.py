def paginate_candidates(report, offset=0, limit=100, search=""):
    candidates = report.get("candidates") or []
    query = search.strip().casefold()

    filtered = [
        candidate
        for candidate in candidates
        if not query or query in candidate.casefold()
    ]

    total = len(filtered)

    return {
        "commit_sha": report.get("commit_sha"),
        "items": filtered[offset : offset + limit],
        "offset": offset,
        "limit": limit,
        "total": total,
        "stored_count": len(candidates),
        "candidate_count": report.get("candidate_count", len(candidates)),
        "has_more": offset + limit < total,
        "complete": not report.get("candidates_truncated", False)
        and len(candidates) == report.get("candidate_count", len(candidates)),
        "execution_verified": False,
    }
