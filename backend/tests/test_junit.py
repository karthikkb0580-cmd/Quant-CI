import pytest

from backend.app.continuous.junit import parse_junit


def test_pytest_identity_parameters_and_outcomes():
    records = parse_junit(b"""<testsuites><testsuite>
    <testcase classname="tests.test_app" name="test_x[a.b]" time="0.01"><properties><property name="quantci.nodeid" value="tests/test_app.py::test_x[a.b]"/></properties><failure message="SECRET">private stack</failure></testcase>
    <testcase classname="tests.test_app" name="test_x[b]"/>
    <testcase name="skipped" time="0"><skipped/></testcase>
    <testcase name="error"><error/></testcase>
    <testcase name="unfinished" status="notrun"/>
    </testsuite></testsuites>""")
    assert records[0].canonical_id == "tests/test_app.py::test_x[a.b]"
    assert records[0].parameter_id == "[a.b]"
    assert [row.status for row in records] == [
        "failed",
        "passed",
        "skipped",
        "error",
        "unknown",
    ]
    assert records[1].duration_seconds is None
    assert records[2].duration_seconds == 0
    assert "SECRET" not in repr(records)


@pytest.mark.parametrize(
    "xml",
    [
        b'<!DOCTYPE x [<!ENTITY a "boom">]><testsuite><testcase name="&a;"/></testsuite>',
        b'<!DOCTYPE x SYSTEM "file:///etc/passwd"><testsuite><testcase name="x"/></testsuite>',
        b"<testsuite>",
        b"<html/>",
        b"<testsuite/>",
        b"<testsuite><testcase/></testsuite>",
        b'<testsuite><testcase name="a" time="nan"/></testsuite>',
        b'<testsuite><testcase name="a" time="-1"/></testsuite>',
        b'<testsuite><testcase name="a"><failure/><skipped/></testcase></testsuite>',
        b'<testsuite><testcase name="a"/><testcase name="a"/></testsuite>',
        b'<testsuite><testcase name="a" file="../secret"/></testsuite>',
    ],
)
def test_invalid_reports_are_rejected(xml):
    with pytest.raises(ValueError):
        parse_junit(xml)


def test_explicit_test_retries_are_distinct():
    records = parse_junit(
        b"""<testsuite><testcase name="a"><failure/></testcase><testcase name="a"><properties><property name="quantci.attempt" value="2"/></properties></testcase></testsuite>"""
    )
    assert [row.attempt for row in records] == [1, 2]


def test_report_byte_limit():
    with pytest.raises(ValueError, match="5 MB"):
        parse_junit(b" " * 5000001)


def test_file_paths_disambiguate_reconstructed_ids_and_unrecognized_status_is_unknown():
    records = parse_junit(
        b'<testsuite><testcase file="tests/a.py" name="test_same"/><testcase file="tests/b.py" name="test_same" status="unknown"/></testsuite>'
    )
    assert records[0].canonical_id != records[1].canonical_id
    assert records[1].status == "unknown"
