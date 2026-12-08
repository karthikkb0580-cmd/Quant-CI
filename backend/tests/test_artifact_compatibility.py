import io
from zipfile import ZipFile

import pytest

from integrations.python_collector.artifact_reader import reports
from integrations.python_collector.github_client import CollectionError


def archive(files):
    buffer = io.BytesIO()

    with ZipFile(buffer, "w") as output:
        for name, content in files.items():
            output.writestr(name, content)

    return buffer.getvalue()


VALID_REPORT = """
<testsuite tests="1">
    <testcase classname="tests.example" name="test_example" time="0.1"/>
</testsuite>
"""


def test_mixed_xml_archive():
    content = archive(
        {
            "metadata.xml": "<metadata><version>1</version></metadata>",
            "junit.xml": VALID_REPORT,
        }
    )

    result = list(reports(content))

    assert len(result) == 1
    assert result[0][0] == "junit.xml"


def test_non_junit_archive():
    content = archive(
        {
            "metadata.xml": "<metadata/>",
        }
    )

    assert list(reports(content)) == []


def test_malformed_xml_rejected():
    content = archive(
        {
            "invalid.xml": "<testsuite>",
        }
    )

    with pytest.raises(CollectionError):
        list(reports(content))


def test_unsafe_path_rejected():
    content = archive(
        {
            "../junit.xml": VALID_REPORT,
        }
    )

    with pytest.raises(CollectionError):
        list(reports(content))


def test_unsafe_xml_rejected():
    content = archive(
        {
            "junit.xml": '<!DOCTYPE testsuite [<!ENTITY x "unsafe">]><testsuite>&x;</testsuite>',
        }
    )

    with pytest.raises(CollectionError):
        list(reports(content))
