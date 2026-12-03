import json
import time
from pathlib import Path
from urllib.request import Request, urlopen


def main():
    root = Path(__file__).resolve().parents[2]
    token = json.loads((root / ".validation/browser-session.json").read_text())["token"]
    base = "http://127.0.0.1:8010/api/v1/repositories"

    def api(path, body=None):
        request = Request(
            base + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers={
                "Authorization": "Bearer " + token,
                "Content-Type": "application/json",
            },
        )
        with urlopen(request, timeout=60) as response:
            return json.load(response)

    repo = api("/connect", {"url": "https://github.com/pytest-dev/pytest"})
    path = f"/{repo['id']}"
    job = api(path + "/collections", {"max_runs": 3, "max_artifacts": 20})
    for _ in range(30):
        job = api(path + "/collections/" + job["id"])
        if job["status"] not in ("queued", "collecting"):
            break
        time.sleep(2)
    evidence = api(path + "/data-quality")
    report = {
        "repository": repo["url"],
        "github_id": repo["external_id"],
        "collection": job,
        "quality": evidence,
        "environment": "isolated local browser validation schema",
        "github_authentication": "none",
    }
    (root / ".validation/public-collection.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
