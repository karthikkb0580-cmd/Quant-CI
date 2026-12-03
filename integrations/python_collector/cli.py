import argparse
import json
import os
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener
from uuid import UUID

from backend.app.intelligence.github import validate_github_url
from integrations.python_collector.collector import discover
from integrations.python_collector.github_client import (
    CollectionError,
    GitHubClient,
    NoRedirect,
)


def main():
    parser = argparse.ArgumentParser(
        description="Collect genuine GitHub JUnit artifacts for QuantCI"
    )
    parser.add_argument(
        "--discover-url",
        help="Read-only public repository discovery without database writes",
    )
    parser.add_argument("--repository-id", default=os.getenv("QUANTCI_REPOSITORY_ID"))
    parser.add_argument("--resume")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--max-runs", type=int, default=100)
    parser.add_argument("--max-artifacts", type=int, default=100)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    github_token = os.getenv("QUANTCI_GITHUB_TOKEN")
    try:
        if args.discover_url:
            url = validate_github_url(args.discover_url).removesuffix(".git")
            slug = "/".join(url.rsplit("/", 2)[-2:])
            client = GitHubClient(github_token)
            metadata = discover(client, slug)
            runs = list(
                client.pages(
                    f"/repos/{slug}/actions/runs",
                    "workflow_runs",
                    min(args.max_runs, 5),
                    {"status": "completed"},
                )
            )
            artifacts = []
            for run in runs:
                artifacts.extend(
                    client.pages(
                        f"/repos/{slug}/actions/runs/{run['id']}/artifacts",
                        "artifacts",
                        10,
                    )
                )
            print(
                json.dumps(
                    {
                        "repository": slug,
                        "metadata": metadata,
                        "runs_examined": len(runs),
                        "artifacts": [
                            {
                                key: item.get(key)
                                for key in ("id", "name", "expired", "size_in_bytes")
                            }
                            for item in artifacts
                        ],
                        "reports_downloaded": 0,
                        "observations_ingested": 0,
                    },
                    indent=2,
                )
            )
            return
        base = os.environ["QUANTCI_API_URL"].rstrip("/")
        parsed = urlsplit(base)
        if (
            parsed.scheme != "https"
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path
        ):
            raise ValueError("QUANTCI_API_URL must be an HTTPS server origin")
        repository_id = str(UUID(args.repository_id))
        path = f"{base}/api/v1/repositories/{repository_id}/collections"
        headers = {
            "Authorization": "Bearer " + os.environ["QUANTCI_API_TOKEN"],
            "Content-Type": "application/json",
        }
        opener = build_opener(NoRedirect())

        def api(url, body=None):
            with opener.open(
                Request(
                    url,
                    data=json.dumps(body).encode() if body is not None else None,
                    headers=headers,
                ),
                timeout=30,
            ) as response:
                content = response.read(1_000_001)
                if len(content) > 1_000_000:
                    raise ValueError("Collection response exceeds size limit")
                return json.loads(content)

        body = {"github_token": github_token}
        if args.resume:
            job = api(f"{path}/{UUID(args.resume)}/resume", body)
        else:
            body.update(
                history_days=args.days,
                max_runs=args.max_runs,
                max_artifacts=args.max_artifacts,
                dry_run=args.dry_run,
            )
            job = api(path, body)
        for _ in range(180):
            if job["status"] not in ("queued", "collecting"):
                print(json.dumps(job, indent=2))
                if job["status"] in (
                    "temporarily_unavailable",
                    "authentication_required",
                    "cancelled",
                ):
                    raise SystemExit(1)
                return
            time.sleep(5)
            job = api(f"{path}/{job['id']}")
        print(
            json.dumps(
                {
                    "id": job["id"],
                    "status": "polling_timeout",
                    "message": "Inspect or resume the server checkpoint",
                }
            )
        )
        raise SystemExit(1)
    except CollectionError as error:
        print(
            json.dumps(
                {"status": "unavailable", "code": error.code, "message": str(error)}
            )
        )
        raise SystemExit(1) from None
    except HTTPError, URLError, ValueError, KeyError, TypeError, TimeoutError:
        print(
            json.dumps(
                {
                    "status": "unavailable",
                    "message": "Collection request failed; check configuration, permissions, and server availability",
                }
            )
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
