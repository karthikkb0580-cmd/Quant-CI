
import pytest

from integrations.quantci_ci.code_scan import scan_source


@pytest.mark.parametrize(
    "source, expected_rule",
    [
        ("eval(user_input)", "QC001"),
        ("exec(user_input)", "QC001"),
        (
            "import os\nos.system(command)",
            "QC002",
        ),
        (
            "import subprocess\nsubprocess.run(command, shell=True)",
            "QC003",
        ),
        (
            "import pickle\npickle.loads(data)",
            "QC004",
        ),
        (
            'db.execute(f"SELECT * FROM users WHERE id={user_id}")',
            "QC005",
        ),
        (
            'api_key = "synthetic-test-value"',
            "QC006",
        ),
        (
            'query = f"SELECT * FROM users WHERE id={user_id}"',
            "QC007",
        ),
        (
            "try:\n    run()\nexcept:\n    pass",
            "QC008",
        ),
    ],
)
def test_risk_detection(source, expected_rule):
    report = scan_source("example.py", source)

    rules = {
        finding["rule_id"]
        for finding in report["findings"]
    }

    assert expected_rule in rules


def test_safe_python():
    report = scan_source(
        "calculator.py",
        "def add(a, b):\n    return a + b",
    )

    assert report["findings"] == []


def test_parameterized_sql():
    report = scan_source(
        "database.py",
        'db.execute("SELECT * FROM users WHERE id = ?", (user_id,))',
    )

    assert report["findings"] == []


def test_payment_classification():
    report = scan_source(
        "services/payment.py",
        "import stripe",
    )

    assert report["potentially_business_critical"]
    assert "payment" in report["business_categories"]


def test_import_alias():
    report = scan_source(
        "example.py",
        "import os as operating_system\noperating_system.system(command)",
    )

    assert any(
        finding["rule_id"] == "QC002"
        for finding in report["findings"]
    )


def test_secret_not_exposed():
    secret = "synthetic-secret-example"

    report = scan_source(
        "settings.py",
        f'api_key = "{secret}"',
    )

    assert secret not in str(report)


def test_invalid_python():
    with pytest.raises(SyntaxError):
        scan_source("invalid.py", "def broken(")
