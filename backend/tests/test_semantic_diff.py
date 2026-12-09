import pytest

from backend.app.intelligence.semantic_diff import (
    MAX_SOURCE_BYTES,
    compare_python,
)


def test_identical_source():
    source = "def calculate():\n    return 10\n"

    result = compare_python(source, source)

    assert result.ast_changed is False
    assert result.symbols == ()


def test_comment_only_change():
    before = "def calculate():\n    return 10\n"
    after = "# Explanation\n" + before

    result = compare_python(before, after)

    assert result.ast_changed is False
    assert result.symbols == ()


def test_function_implementation():
    result = compare_python(
        "def calculate():\n    return 10",
        "def calculate():\n    return 20",
    )

    change = result.symbols[0]

    assert result.ast_changed
    assert change.name == "calculate"
    assert change.change_type == "modified"
    assert change.implementation_changed
    assert not change.signature_changed


def test_function_signature():
    result = compare_python(
        "def calculate(x):\n    return x",
        "def calculate(x, y=0):\n    return x",
    )

    change = result.symbols[0]

    assert change.signature_changed
    assert not change.implementation_changed


def test_added_function():
    result = compare_python(
        "",
        "def calculate():\n    return 10",
    )

    assert result.symbols[0].change_type == "added"


def test_deleted_function():
    result = compare_python(
        "def calculate():\n    return 10",
        "",
    )

    assert result.symbols[0].change_type == "deleted"


def test_decorator_removed():
    result = compare_python(
        "@requires_admin\ndef access():\n    return True",
        "def access():\n    return True",
    )

    assert result.symbols[0].decorators_changed


def test_import_change():
    result = compare_python(
        "import json",
        "import yaml",
    )

    assert result.imports_changed
    assert result.module_scope_changed


def test_module_constant():
    result = compare_python(
        "LIMIT = 10",
        "LIMIT = 20",
    )

    assert result.module_scope_changed


def test_class_method_change():
    result = compare_python(
        "class Service:\n    def run(self):\n        return 1",
        "class Service:\n    def run(self):\n        return 2",
    )

    changes = {item.name: item for item in result.symbols}

    assert changes["Service.run"].implementation_changed


def test_async_conversion():
    result = compare_python(
        "async def run():\n    return 1",
        "def run():\n    return 1",
    )

    assert result.symbols[0].signature_changed


def test_nested_function_change():
    result = compare_python(
        "def outer():\n    def inner():\n        return 1",
        "def outer():\n    def inner():\n        return 2",
    )

    assert result.symbols[0].implementation_changed


def test_type_comment_change():
    result = compare_python(
        "x = 1  # type: int",
        "x = 1  # type: str",
    )

    assert result.ast_changed


def test_definition_order_change():
    result = compare_python(
        "def a(): pass\ndef b(): pass",
        "def b(): pass\ndef a(): pass",
    )

    assert result.ast_changed
    assert result.module_scope_changed


def test_invalid_source():
    with pytest.raises(SyntaxError):
        compare_python("", "def invalid(")


def test_duplicate_definition():
    with pytest.raises(ValueError):
        compare_python(
            "",
            "def run(): pass\ndef run(): pass",
        )


def test_source_size_limit():
    with pytest.raises(ValueError):
        compare_python(
            "",
            " " * (MAX_SOURCE_BYTES + 1),
        )


def test_added_empty_file():
    result = compare_python(None, b"")

    assert result.ast_changed


def test_deleted_empty_file():
    result = compare_python(b"", None)

    assert result.ast_changed


def test_source_is_never_executed():
    result = compare_python(
        "",
        "raise RuntimeError('must not execute')",
    )

    assert result.ast_changed
