import re
import shutil
import stat
import zipfile
from pathlib import Path, PurePosixPath


MAX_FILES = 10000
MAX_EXPANDED_BYTES = 1_000_000_000
MAX_RATIO = 200
MAX_DEPTH = 20

INVALID_PART = re.compile(r'[<>:"\\|?*\x00-\x1f]')
DRIVE_PREFIX = re.compile(r"^[a-zA-Z]:")
WINDOWS_RESERVED = re.compile(
    r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?$",
    re.IGNORECASE,
)


class ArchiveSecurityError(ValueError):
    pass


def validate_member_name(name: str) -> tuple[str, ...]:
    if not name or "\x00" in name:
        raise ArchiveSecurityError("Invalid archive member name")

    if name.startswith("/") or "\\" in name or DRIVE_PREFIX.match(name):
        raise ArchiveSecurityError("Unsafe archive member path")

    parts = PurePosixPath(name).parts

    if not parts or len(parts) > MAX_DEPTH:
        raise ArchiveSecurityError("Invalid archive nesting depth")

    for part in parts:
        if part in {".", ".."}:
            raise ArchiveSecurityError("Archive path traversal detected")

        if (
            INVALID_PART.search(part)
            or part.endswith(".")
            or part.endswith(" ")
            or WINDOWS_RESERVED.match(part)
        ):
            raise ArchiveSecurityError("Unsafe archive filename")

    return parts


def validate_archive(path: Path) -> dict:
    if not zipfile.is_zipfile(path):
        raise ArchiveSecurityError("File is not a valid ZIP archive")

    total_size = 0
    file_count = 0
    seen = set()
    files = set()
    directories = set()

    try:
        with zipfile.ZipFile(path) as archive:
            members = archive.infolist()

            if len(members) > MAX_FILES:
                raise ArchiveSecurityError("Too many archive members")

            for member in members:
                parts = validate_member_name(member.filename)
                normalized = "/".join(parts).casefold()

                if normalized in seen:
                    raise ArchiveSecurityError("Duplicate archive path")

                seen.add(normalized)

                ancestors = {
                    "/".join(parts[:index]).casefold()
                    for index in range(1, len(parts))
                }

                if member.is_dir():
                    directories.add(normalized)
                else:
                    files.add(normalized)

                directories.update(ancestors)

                if files.intersection(directories):
                    raise ArchiveSecurityError(
                        "Conflicting archive file and directory paths"
                    )

                mode = (member.external_attr >> 16) & 0xFFFF
                file_type = stat.S_IFMT(mode)

                if file_type not in {0, stat.S_IFREG, stat.S_IFDIR}:
                    raise ArchiveSecurityError("Unsafe archive member type")

                if member.flag_bits & 0x1:
                    raise ArchiveSecurityError("Encrypted archives are not supported")

                if member.compress_type not in {
                    zipfile.ZIP_STORED,
                    zipfile.ZIP_DEFLATED,
                }:
                    raise ArchiveSecurityError("Unsupported ZIP compression method")

                if member.is_dir():
                    continue

                file_count += 1
                total_size += member.file_size

                if total_size > MAX_EXPANDED_BYTES:
                    raise ArchiveSecurityError("Expanded archive exceeds limit")

                if member.file_size > 0:
                    if member.compress_size == 0:
                        raise ArchiveSecurityError("Invalid compression size")

                    ratio = member.file_size / member.compress_size

                    if ratio > MAX_RATIO:
                        raise ArchiveSecurityError("Excessive compression ratio")

            if file_count == 0:
                raise ArchiveSecurityError("Archive contains no files")

            return {
                "file_count": file_count,
                "expanded_bytes": total_size,
            }

    except (zipfile.BadZipFile, EOFError, OSError) as exc:
        raise ArchiveSecurityError("Invalid or corrupted ZIP archive") from exc


def extract_archive(path: Path, destination: Path) -> dict:
    metadata = validate_archive(path)

    destination.mkdir(parents=True, exist_ok=False)

    extracted_bytes = 0

    try:
        with zipfile.ZipFile(path) as archive:
            for member in archive.infolist():
                parts = validate_member_name(member.filename)
                target = destination.joinpath(*parts)

                if member.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue

                target.parent.mkdir(parents=True, exist_ok=True)

                if target.exists():
                    raise ArchiveSecurityError("Conflicting archive paths")

                with archive.open(member, "r") as source:
                    with target.open("xb") as output:
                        while True:
                            chunk = source.read(1024 * 1024)

                            if not chunk:
                                break

                            extracted_bytes += len(chunk)

                            if extracted_bytes > MAX_EXPANDED_BYTES:
                                raise ArchiveSecurityError(
                                    "Expanded archive exceeds limit"
                                )

                            output.write(chunk)

        if extracted_bytes != metadata["expanded_bytes"]:
            raise ArchiveSecurityError("Extracted size mismatch")

        return metadata

    except Exception:
        shutil.rmtree(destination, ignore_errors=True)
        raise
