import ast
from dataclasses import dataclass


DEFINITION_TYPES = (
    ast.FunctionDef,
    ast.AsyncFunctionDef,
    ast.ClassDef,
)

MAX_SOURCE_BYTES = 256_000


@dataclass(frozen=True)
class SymbolSnapshot:
    kind: str
    signature: tuple[str, ...]
    decorators: tuple[str, ...]
    body: tuple[str, ...]
    line: int


@dataclass(frozen=True)
class SymbolChange:
    name: str
    change_type: str
    previous_kind: str | None
    current_kind: str | None
    signature_changed: bool
    decorators_changed: bool
    implementation_changed: bool
    previous_line: int | None
    current_line: int | None


@dataclass(frozen=True)
class SemanticDiff:
    ast_changed: bool
    imports_changed: bool
    module_scope_changed: bool
    symbols: tuple[SymbolChange, ...]


def dump(node):
    if node is None:
        return ""

    return ast.dump(node, include_attributes=False)


def parse_source(source):
    if source is None:
        return ast.Module(body=[], type_ignores=[])

    size = len(source.encode("utf-8")) if isinstance(source, str) else len(source)

    if size > MAX_SOURCE_BYTES:
        raise ValueError("Python source exceeds analysis limit")

    return ast.parse(source, type_comments=True)


def definition_signature(node):
    type_parameters = tuple(dump(item) for item in getattr(node, "type_params", ()))

    if isinstance(node, ast.ClassDef):
        return (
            type(node).__name__,
            *(dump(item) for item in node.bases),
            *(dump(item) for item in node.keywords),
            *type_parameters,
        )

    return (
        type(node).__name__,
        dump(node.args),
        dump(node.returns),
        repr(node.type_comment),
        *type_parameters,
    )


def collect_symbols(tree):
    symbols = {}

    def visit(statements, prefix=""):
        for node in statements:
            if not isinstance(node, DEFINITION_TYPES):
                continue

            name = f"{prefix}{node.name}"

            if name in symbols:
                raise ValueError("Ambiguous repeated symbol definition")

            symbols[name] = SymbolSnapshot(
                kind=type(node).__name__,
                signature=definition_signature(node),
                decorators=tuple(dump(item) for item in node.decorator_list),
                body=tuple(dump(item) for item in node.body),
                line=node.lineno,
            )

            if isinstance(node, ast.ClassDef):
                visit(node.body, f"{name}.")

    visit(tree.body)

    return symbols


def collect_imports(tree):
    return tuple(
        dump(node)
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
    )


def module_scope(tree):
    return tuple(
        (
            type(node).__name__,
            node.name,
        )
        if isinstance(node, DEFINITION_TYPES)
        else dump(node)
        for node in tree.body
    )


def compare_python(before, after):
    old_tree = parse_source(before)
    new_tree = parse_source(after)

    old_symbols = collect_symbols(old_tree)
    new_symbols = collect_symbols(new_tree)

    changes = []

    for name in sorted(old_symbols.keys() | new_symbols.keys()):
        old = old_symbols.get(name)
        new = new_symbols.get(name)

        if old is None:
            changes.append(
                SymbolChange(
                    name=name,
                    change_type="added",
                    previous_kind=None,
                    current_kind=new.kind,
                    signature_changed=True,
                    decorators_changed=bool(new.decorators),
                    implementation_changed=True,
                    previous_line=None,
                    current_line=new.line,
                )
            )
            continue

        if new is None:
            changes.append(
                SymbolChange(
                    name=name,
                    change_type="deleted",
                    previous_kind=old.kind,
                    current_kind=None,
                    signature_changed=True,
                    decorators_changed=bool(old.decorators),
                    implementation_changed=True,
                    previous_line=old.line,
                    current_line=None,
                )
            )
            continue

        signature_changed = old.signature != new.signature
        decorators_changed = old.decorators != new.decorators
        implementation_changed = old.body != new.body

        if not any(
            (
                signature_changed,
                decorators_changed,
                implementation_changed,
            )
        ):
            continue

        changes.append(
            SymbolChange(
                name=name,
                change_type="modified",
                previous_kind=old.kind,
                current_kind=new.kind,
                signature_changed=signature_changed,
                decorators_changed=decorators_changed,
                implementation_changed=implementation_changed,
                previous_line=old.line,
                current_line=new.line,
            )
        )

    return SemanticDiff(
        ast_changed=(
            (before is None) != (after is None) or dump(old_tree) != dump(new_tree)
        ),
        imports_changed=(collect_imports(old_tree) != collect_imports(new_tree)),
        module_scope_changed=(module_scope(old_tree) != module_scope(new_tree)),
        symbols=tuple(changes),
    )
