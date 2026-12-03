import math
from dataclasses import dataclass
from pathlib import PurePosixPath
from xml.etree.ElementTree import ParseError

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import fromstring

MAX_REPORT_BYTES = 5_000_000
MAX_TEST_RECORDS = 20000


@dataclass(frozen=True)
class Execution:
    canonical_id: str
    framework: str
    name: str
    class_name: str | None
    file_path: str | None
    parameter_id: str | None
    attempt: int
    status: str
    duration_seconds: float | None


def relative_path(value: str) -> str:
    value = value.replace("\\", "/")
    path = PurePosixPath(value)
    if (
        not value
        or len(value) > 1024
        or path.is_absolute()
        or ".." in path.parts
        or ":" in value
        or any(ord(char) < 32 for char in value)
    ):
        raise ValueError("Test paths must be relative repository paths")
    return path.as_posix()


def canonical_nodeid(value: str) -> str:
    if len(value) > 1024 or not value.strip() or any(ord(char) < 32 for char in value):
        raise ValueError("Invalid pytest node identifier")
    path, separator, rest = value.partition("::")
    if not separator or not rest:
        raise ValueError("A pytest node identifier must include its test name")
    return relative_path(path) + "::" + rest


def parse_junit(content: bytes, default_attempt: int = 1) -> list[Execution]:
    if len(content) > MAX_REPORT_BYTES:
        raise ValueError("JUnit report exceeds the 5 MB limit")
    try:
        root = fromstring(
            content, forbid_dtd=True, forbid_entities=True, forbid_external=True
        )
    except DefusedXmlException, ParseError, ValueError:
        raise ValueError("Invalid or unsafe JUnit XML") from None
    if root.tag not in {"testsuite", "testsuites"}:
        raise ValueError("Expected a testsuite or testsuites root")
    stack = [(root, 0)]
    nodes = 0
    while stack:
        element, depth = stack.pop()
        nodes += 1
        if depth > 32 or nodes > 150000:
            raise ValueError("JUnit document is too complex")
        stack.extend((child, depth + 1) for child in element)
    records = []
    identities = set()
    for case in root.iter("testcase"):
        if len(records) >= MAX_TEST_RECORDS:
            raise ValueError("JUnit report exceeds the 20,000 record limit")
        name = case.get("name", "")
        class_name = case.get("classname") or None
        if (
            not name.strip()
            or len(name) > 512
            or (class_name and len(class_name) > 512)
        ):
            raise ValueError("Test cases need a bounded, nonempty name")
        properties = {}
        for item in case.findall("./properties/property"):
            key = item.get("name", "")
            if key.startswith("quantci."):
                if key in properties:
                    raise ValueError("Duplicate Quant Ci report property")
                properties[key] = item.get("value", "")
        nodeid = properties.get("quantci.nodeid")
        file_path = relative_path(case.get("file")) if case.get("file") else None
        if nodeid:
            canonical = canonical_nodeid(nodeid)
            file_path = canonical.partition("::")[0]
        else:
            canonical = f"junit:{file_path + ':' if file_path else ''}{class_name or ''}::{name}"
            if len(canonical) > 1024:
                raise ValueError("Test identifier is too long")
        try:
            attempt = int(properties.get("quantci.attempt", default_attempt))
        except ValueError:
            raise ValueError("Invalid execution attempt") from None
        if not 1 <= attempt <= 1000:
            raise ValueError("Execution attempt must be between 1 and 1000")
        identity = (canonical, attempt)
        if identity in identities:
            raise ValueError(
                "Ambiguous duplicate test identity; provide distinct execution attempts"
            )
        identities.add(identity)
        duration_raw = case.get("time")
        duration = None
        if duration_raw is not None:
            try:
                duration = float(duration_raw)
            except ValueError:
                raise ValueError("Invalid test duration") from None
            if not math.isfinite(duration) or duration < 0:
                raise ValueError("Test duration must be finite and nonnegative")
        outcomes = [
            tag for tag in ("failure", "error", "skipped") if case.find(tag) is not None
        ]
        if len(outcomes) > 1:
            raise ValueError("Conflicting test outcomes")
        status = (
            {"failure": "failed", "error": "error", "skipped": "skipped"}.get(
                outcomes[0], "unknown"
            )
            if outcomes
            else "passed"
        )
        if not outcomes and case.get("status") not in {
            None,
            "run",
            "passed",
            "success",
        }:
            status = "unknown"
        parameter = (
            name[name.find("[") :] if "[" in name and name.endswith("]") else None
        )
        records.append(
            Execution(
                canonical,
                "pytest" if nodeid else "junit",
                name,
                class_name,
                file_path,
                parameter,
                attempt,
                status,
                duration,
            )
        )
    if not records:
        raise ValueError("Report contains no test executions")
    return records
