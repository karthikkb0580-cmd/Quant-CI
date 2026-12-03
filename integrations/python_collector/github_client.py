import json
import random
import time
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class CollectionError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class GitHubClient:
    def __init__(self, token=None, opener=None, sleep=time.sleep):
        self.token = token
        self.opener = opener or build_opener(NoRedirect())
        self.sleep = sleep
        self.cache = {}

    def request(self, url, limit=5_000_000, download=False):
        parsed = urlsplit(url)
        host = parsed.hostname or ""
        allowed = (
            host == "api.github.com"
            if not download
            else (
                host == "results-receiver.actions.githubusercontent.com"
                or host.endswith(
                    (".blob.core.windows.net", ".actions.githubusercontent.com")
                )
                or host == "objects.githubusercontent.com"
            )
        )
        if (
            not allowed
            or parsed.scheme != "https"
            or parsed.username
            or parsed.password
            or parsed.port
            or parsed.fragment
        ):
            raise CollectionError(
                "unsafe_redirect", "GitHub returned an unsupported download destination"
            )
        headers = {"User-Agent": "QuantCI", "Accept": "application/vnd.github+json"}
        if not download:
            headers["X-GitHub-Api-Version"] = "2026-03-10"
            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"
            if url in self.cache:
                headers["If-None-Match"] = self.cache[url][0]
        for attempt in range(4):
            try:
                with self.opener.open(
                    Request(url, headers=headers), timeout=20
                ) as response:
                    content = response.read(limit + 1)
                    if len(content) > limit:
                        raise CollectionError(
                            "size_limit",
                            "GitHub response exceeds the configured size limit",
                        )
                    if not download and response.headers.get("ETag"):
                        if len(self.cache) >= 32:
                            self.cache.pop(next(iter(self.cache)))
                        self.cache[url] = (response.headers["ETag"], content)
                    return content
            except HTTPError as error:
                status, response_headers = error.code, error.headers
                error.close()
                if status == 304 and url in self.cache:
                    return self.cache[url][1]
                if status == 302 and not download and parsed.path.endswith("/zip"):
                    return self.request(
                        response_headers.get("Location", ""), limit, download=True
                    )
                rate_limited = status == 429 or (
                    status == 403
                    and (
                        response_headers.get("X-RateLimit-Remaining") == "0"
                        or response_headers.get("Retry-After")
                    )
                )
                if not rate_limited and status not in (500, 502, 503, 504):
                    code = {
                        401: "authentication_required",
                        403: "access_denied",
                        404: "not_found",
                        410: "expired_artifact",
                    }.get(status, "github_error")
                    raise CollectionError(
                        code, f"GitHub request failed (HTTP {status})"
                    ) from None
                delay = 2**attempt + random.random()
                try:
                    retry = response_headers.get("Retry-After")
                    if retry:
                        try:
                            delay = max(delay, float(retry))
                        except ValueError:
                            delay = max(
                                delay,
                                parsedate_to_datetime(retry).timestamp() - time.time(),
                            )
                    elif response_headers.get("X-RateLimit-Remaining") == "0":
                        delay = max(
                            delay,
                            float(response_headers.get("X-RateLimit-Reset", 0))
                            - time.time(),
                        )
                except ValueError, TypeError, OverflowError:
                    delay = 60
                if delay > 30 or attempt == 3:
                    raise CollectionError(
                        "rate_limited" if rate_limited else "github_unavailable",
                        "Collection temporarily unavailable; retry later",
                    ) from None
                self.sleep(delay)
            except URLError, TimeoutError, OSError:
                if attempt == 3:
                    raise CollectionError(
                        "network_error", "GitHub could not be reached"
                    ) from None
                self.sleep(2**attempt + random.random())
        raise CollectionError(
            "github_unavailable", "Collection temporarily unavailable"
        )

    def get(self, path, params=None):
        if not path.startswith("/repos/") or ".." in path:
            raise CollectionError("invalid_path", "Invalid GitHub API path")
        content = self.request(
            "https://api.github.com"
            + path
            + ("?" + urlencode(params) if params else "")
        )
        try:
            result = json.loads(content)
            if not isinstance(result, dict):
                raise TypeError
            return result
        except ValueError, UnicodeError, TypeError:
            raise CollectionError(
                "invalid_response", "GitHub returned invalid JSON"
            ) from None

    def pages(self, path, key, limit=100, params=None):
        remaining = limit
        for page in range(1, (limit + 99) // 100 + 1):
            data = self.get(path, {**(params or {}), "per_page": 100, "page": page})
            items = data.get(key)
            if not isinstance(items, list) or any(
                not isinstance(item, dict) for item in items
            ):
                raise CollectionError(
                    "invalid_response", "GitHub returned an invalid collection"
                )
            yield from items[:remaining]
            remaining -= len(items)
            if remaining <= 0 or len(items) < 100:
                break

    def artifact(self, repository, artifact_id):
        if not isinstance(artifact_id, int) or artifact_id <= 0:
            raise CollectionError("invalid_response", "Invalid artifact identity")
        return self.request(
            f"https://api.github.com/repos/{repository}/actions/artifacts/{artifact_id}/zip",
            20_000_000,
        )
