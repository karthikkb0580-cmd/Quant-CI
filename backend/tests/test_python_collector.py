import io
import json
import stat
from urllib.error import HTTPError
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pytest

from integrations.python_collector.artifact_reader import reports
from integrations.python_collector.github_client import CollectionError, GitHubClient


class Response(io.BytesIO):
    def __init__(self, value=b"{}", headers=None):
        super().__init__(value)
        self.headers = headers or {}


class Opener:
    def __init__(self, *responses):
        self.responses = iter(responses)
        self.requests = []

    def open(self, request, timeout):
        self.requests.append(request)
        value = next(self.responses)
        if isinstance(value, Exception):
            raise value
        return value


def error(status, headers=None):
    return HTTPError(
        "https://api.github.com/repos/org/repo", status, "error", headers or {}, None
    )


def archive(
    name="nested/junit.xml",
    content=b'<testsuite><testcase name="a"/></testsuite>',
    mode=None,
):
    output = io.BytesIO()
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as handle:
        info = ZipInfo(name)
        if mode:
            info.external_attr = mode << 16
        handle.writestr(info, content)
    return output.getvalue()


def test_download_drops_credentials_and_does_not_follow_second_redirect():
    location = "https://example.blob.core.windows.net/artifact?signature=secret"
    opener = Opener(error(302, {"Location": location}), Response(b"zip"))
    client = GitHubClient("secret-token", opener=opener)
    assert client.artifact("org/repo", 1) == b"zip"
    assert opener.requests[0].get_header("Authorization") == "Bearer secret-token"
    assert opener.requests[1].get_header("Authorization") is None
    opener = Opener(
        error(302, {"Location": location}),
        error(302, {"Location": "https://evil.invalid"}),
    )
    with pytest.raises(CollectionError):
        GitHubClient("secret", opener=opener).artifact("org/repo", 1)
    assert len(opener.requests) == 2


@pytest.mark.parametrize(
    "url",
    [
        "http://objects.githubusercontent.com/a",
        "https://api.github.com.evil.invalid/a",
        "https://127.0.0.1/a",
        "https://objects.githubusercontent.com@evil.invalid/a",
        "https://objects.githubusercontent.com:443/a",
    ],
)
def test_untrusted_redirect_is_rejected(url):
    opener = Opener(error(302, {"Location": url}))
    with pytest.raises(CollectionError, match="unsupported"):
        GitHubClient("secret", opener=opener).artifact("org/repo", 1)
    assert len(opener.requests) == 1


def test_pagination_limits_and_conditional_requests():
    opener = Opener(
        Response(
            json.dumps({"workflow_runs": [{"id": i} for i in range(100)]}).encode()
        ),
        Response(b'{"workflow_runs":[{"id":100}]}'),
    )
    assert (
        len(
            list(
                GitHubClient(opener=opener).pages(
                    "/repos/org/repo/actions/runs", "workflow_runs", 101
                )
            )
        )
        == 101
    )
    assert "page=2" in opener.requests[1].full_url
    opener = Opener(Response(b'{"id":1}', {"ETag": '"abc"'}), error(304))
    client = GitHubClient(opener=opener)
    assert client.get("/repos/org/repo") == client.get("/repos/org/repo") == {"id": 1}
    assert opener.requests[1].get_header("If-none-match") == '"abc"'


@pytest.mark.parametrize("status", [401, 403, 404, 410])
def test_permanent_errors_are_not_retried(status):
    opener = Opener(error(status))
    with pytest.raises(CollectionError):
        GitHubClient(opener=opener).get("/repos/org/repo")
    assert len(opener.requests) == 1


def test_retry_after_is_respected_and_long_wait_is_resumable():
    delays = []
    opener = Opener(error(429, {"Retry-After": "3"}), error(503), Response())
    assert GitHubClient(opener=opener, sleep=delays.append).get("/repos/org/repo") == {}
    assert delays[0] >= 3
    assert len(delays) == 2
    with pytest.raises(CollectionError) as caught:
        GitHubClient(
            opener=Opener(error(429, {"Retry-After": "1000"})), sleep=delays.append
        ).get("/repos/org/repo")
    assert caught.value.code == "rate_limited"
    assert len(delays) == 2


def test_retry_is_bounded_and_invalid_json_is_rejected():
    delays = []
    opener = Opener(*(error(500) for _ in range(4)))
    with pytest.raises(CollectionError):
        GitHubClient(opener=opener, sleep=delays.append).get("/repos/org/repo")
    assert len(delays) == 3
    for content in (b"not json", b"[]", b"null"):
        with pytest.raises(CollectionError):
            GitHubClient(opener=Opener(Response(content))).get("/repos/org/repo")


def test_response_size_is_bounded():
    with pytest.raises(CollectionError, match="size limit"):
        GitHubClient(opener=Opener(Response(b"x" * 11))).request(
            "https://api.github.com/repos/a/b", limit=10
        )


def test_junit_archive_preserves_unknown_duration_and_skipped_outcome():
    from backend.app.continuous.junit import parse_junit

    xml = b'<testsuite><testcase name="a"><skipped/></testcase></testsuite>'
    result = list(reports(archive(content=xml)))
    assert result == [("nested/junit.xml", xml.decode())]
    record = parse_junit(result[0][1].encode())[0]
    assert record.status == "skipped"
    assert record.duration_seconds is None


@pytest.mark.parametrize(
    "name",
    [
        "../junit.xml",
        "/junit.xml",
        "C:/junit.xml",
        "a/../../junit.xml",
        "a\\..\\junit.xml",
        "nested.zip",
        "/".join(["deep"] * 13) + "/junit.xml",
    ],
)
def test_archive_paths_and_nested_archives_are_rejected(name):
    with pytest.raises(CollectionError):
        list(reports(archive(name)))


def test_symlinks_dtd_malformed_and_bombs_are_rejected():
    bad = [
        archive(mode=stat.S_IFLNK | 0o777),
        archive(
            content=b'<!DOCTYPE x [<!ENTITY y SYSTEM "file:///secret">]><testsuite/>'
        ),
        archive(content=b"not XML"),
        b"not a zip",
    ]
    output = io.BytesIO()
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as handle:
        handle.writestr("large.xml", b"x" * 1000000)
    bad.append(output.getvalue())
    for value in bad:
        with pytest.raises(CollectionError):
            list(reports(value))


def test_archive_entry_limit():
    output = io.BytesIO()
    with ZipFile(output, "w") as handle:
        for index in range(501):
            handle.writestr(f"{index}.txt", b"")
    with pytest.raises(CollectionError):
        list(reports(output.getvalue()))
