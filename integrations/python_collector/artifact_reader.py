import io
import stat
from pathlib import PurePosixPath
from zipfile import BadZipFile, ZipFile

from backend.app.continuous.junit import MAX_REPORT_BYTES, parse_junit
from integrations.python_collector.github_client import CollectionError


def reports(content):
    if len(content) > 20_000_000:
        raise CollectionError(
            "unsafe_archive", "Artifact exceeds the download size limit"
        )
    try:
        with ZipFile(io.BytesIO(content)) as archive:
            entries = archive.infolist()
            if (
                len(entries) > 500
                or sum(entry.file_size for entry in entries) > 50_000_000
            ):
                raise ValueError("Archive size or entry count exceeds the limit")
            seen = set()
            selected = []
            for entry in entries:
                name = entry.filename.replace("\\", "/")
                path = PurePosixPath(name)
                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or ":" in name
                    or len(path.parts) > 12
                    or len(name) > 1024
                    or any(ord(c) < 32 for c in name)
                ):
                    raise ValueError("Unsafe archive path")
                if (
                    name in seen
                    or stat.S_ISLNK(entry.external_attr >> 16)
                    or entry.flag_bits & 1
                ):
                    raise ValueError("Duplicate, encrypted, or symbolic-link entry")
                seen.add(name)
                if (
                    entry.file_size > 10_000_000
                    or entry.file_size / max(1, entry.compress_size) > 100
                ):
                    raise ValueError("Archive decompression limit exceeded")
                if path.suffix.lower() in (".zip", ".tar", ".gz", ".7z"):
                    raise ValueError("Nested archives are not supported")
                if not entry.is_dir() and path.suffix.lower() == ".xml":
                    if entry.file_size > MAX_REPORT_BYTES:
                        raise ValueError("JUnit file exceeds the report size limit")
                    selected.append(entry)
            if len(selected) > 50:
                raise ValueError("Artifact contains too many XML reports")
            for entry in selected:
                with archive.open(entry) as stream:
                    xml = stream.read(MAX_REPORT_BYTES + 1)
                try:
                    parse_junit(xml)
                except ValueError as error:
                    if str(error) == "Expected a testsuite or testsuites root":
                        continue
                    raise
                yield entry.filename, xml.decode("utf-8-sig")
    except (
        BadZipFile,
        ValueError,
        RuntimeError,
        UnicodeError,
        NotImplementedError,
        OSError,
    ):
        raise CollectionError(
            "unsafe_archive",
            "Artifact is invalid, unsafe, or contains unsupported JUnit reports",
        ) from None
