import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

GITHUB_REPO_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")

MAX_REPOSITORY_BYTES = 500_000_000
CLONE_TIMEOUT_SECONDS = 90


class GitHubImportError(ValueError):
    pass


def validate_github_url(url: str) -> str:
    if not isinstance(url, str) or len(url) > 300:
        raise GitHubImportError("Invalid repository URL")

    parsed = urlsplit(url)

    if parsed.scheme != "https":
        raise GitHubImportError("Only HTTPS repositories are supported")

    if parsed.hostname != "github.com":
        raise GitHubImportError("Only github.com repositories are supported")

    if parsed.username or parsed.password or parsed.port:
        raise GitHubImportError("Credentials and custom ports are not allowed")

    if parsed.query or parsed.fragment:
        raise GitHubImportError("Query strings and fragments are not allowed")

    repository = parsed.path.strip("/")

    repository = repository.removesuffix(".git")

    if not GITHUB_REPO_PATTERN.fullmatch(repository):
        raise GitHubImportError("Invalid GitHub repository path")

    owner, name = repository.split("/")

    if owner in {".", ".."} or name in {".", ".."}:
        raise GitHubImportError("Invalid repository name")

    return f"https://github.com/{owner}/{name}.git"


def directory_size(root: Path) -> int:
    total = 0

    for path in root.rglob("*"):
        if path.is_file() and not path.is_symlink():
            total += path.stat().st_size

    return total


def clone_public_repository(url: str, destination: Path) -> dict:
    validated_url = validate_github_url(url)

    if destination.exists():
        raise GitHubImportError("Destination already exists")

    if shutil.which("git") is None:
        raise GitHubImportError("Git is not installed")

    command = [
        "git",
        "-c",
        "credential.helper=",
        "-c",
        "core.hooksPath=NUL",
        "clone",
        "--depth",
        "1",
        "--single-branch",
        "--no-tags",
        "--no-checkout",
        validated_url,
        str(destination),
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=CLONE_TIMEOUT_SECONDS,
            check=False,
            env={
                **__import__("os").environ,
                "GIT_TERMINAL_PROMPT": "0",
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_LFS_SKIP_SMUDGE": "1",
            },
        )

        if result.returncode != 0:
            raise GitHubImportError("GitHub clone failed")

        if directory_size(destination) > MAX_REPOSITORY_BYTES:
            raise GitHubImportError("Repository exceeds size limit")

        checkout = subprocess.run(
            [
                "git",
                "-C",
                str(destination),
                "-c",
                "core.hooksPath=NUL",
                "checkout",
                "--force",
                "HEAD",
            ],
            capture_output=True,
            text=True,
            timeout=CLONE_TIMEOUT_SECONDS,
            check=False,
            env={
                **__import__("os").environ,
                "GIT_TERMINAL_PROMPT": "0",
                "GIT_LFS_SKIP_SMUDGE": "1",
            },
        )

        if checkout.returncode != 0:
            raise GitHubImportError("Repository checkout failed")

        if directory_size(destination) > MAX_REPOSITORY_BYTES:
            raise GitHubImportError("Repository exceeds size limit")

        revision = subprocess.run(
            [
                "git",
                "-C",
                str(destination),
                "rev-parse",
                "HEAD",
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )

        commit_sha = revision.stdout.strip()

        if revision.returncode != 0 or not re.fullmatch(
            r"[0-9a-fA-F]{40,64}", commit_sha
        ):
            raise GitHubImportError("Unable to identify analyzed commit")

        shutil.rmtree(destination / ".git", ignore_errors=True)

        return {
            "commit_sha": commit_sha,
            "repository_url": validated_url,
            "repository_bytes": directory_size(destination),
        }

    except subprocess.TimeoutExpired as exc:
        raise GitHubImportError("Repository import timed out") from exc

    except Exception:
        shutil.rmtree(destination, ignore_errors=True)
        raise
