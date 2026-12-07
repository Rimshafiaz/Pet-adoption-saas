import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app"

ALLOWED_APP_IMPORTS = {
    "core": {"app.core"},
    "enums": set(),
    "exceptions": {"app.core.exceptions"},
    "models": {"app.models", "app.enums"},
    "schemas": {"app.schemas", "app.enums"},
    "rules": {"app.enums", "app.core.exceptions"},
    "repositories": {"app.models", "app.enums"},
    "services": {
        "app.repositories",
        "app.rules",
        "app.models",
        "app.schemas",
        "app.enums",
        "app.exceptions",
        "app.core",
    },
    "dependencies": {"app.core", "app.models", "app.enums"},
    "routers": {
        "app.dependencies",
        "app.services",
        "app.schemas",
        "app.models",
        "app.core",
    },
}

FRAMEWORKS = {"fastapi", "starlette", "sqlalchemy", "pydantic", "pydantic_settings"}

FORBIDDEN_THIRD_PARTY = {
    "enums": FRAMEWORKS,
    "exceptions": FRAMEWORKS,
    "rules": FRAMEWORKS,
    "repositories": {"fastapi", "starlette"},
    "services": {"fastapi", "starlette"},
    "routers": {"sqlalchemy"},
    "models": {"fastapi", "starlette", "pydantic"},
}

FORBIDDEN_CALLS = {
    "routers": {
        "commit",
        "rollback",
        "flush",
        "refresh",
        "execute",
        "scalar",
        "scalars",
    },
    "repositories": {"commit", "rollback"},
}

PURE_MODULES = ["core/exceptions.py"]


def layer_of(path: Path) -> str:
    relative = path.relative_to(APP)
    return relative.parts[0] if len(relative.parts) > 1 else relative.stem


def imported_modules(tree: ast.Module) -> set[str]:
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
            if node.module in {"app", "app.services", "app.repositories", "app.rules"}:
                modules.update(f"{node.module}.{alias.name}" for alias in node.names)
    return modules


def called_attributes(tree: ast.Module) -> set[str]:
    return {
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }


def within(module: str, prefixes: set[str]) -> bool:
    return any(
        module == prefix or module.startswith(f"{prefix}.") for prefix in prefixes
    )


MODULES = sorted(
    path
    for path in APP.rglob("*.py")
    if path.name != "__init__.py" and path.name != "main.py"
)


def module_id(path: Path) -> str:
    return str(path.relative_to(APP))


def test_every_module_belongs_to_a_known_layer():
    unknown = [module_id(p) for p in MODULES if layer_of(p) not in ALLOWED_APP_IMPORTS]
    assert unknown == []


@pytest.mark.parametrize("path", MODULES, ids=module_id)
def test_imports_follow_layer_rules(path: Path):
    layer = layer_of(path)
    own = {f"app.{layer}"}
    imports = imported_modules(ast.parse(path.read_text()))
    app_imports = {m for m in imports if m == "app" or m.startswith("app.")}
    disallowed = {
        m for m in app_imports if not within(m, ALLOWED_APP_IMPORTS[layer] | own)
    }
    if layer == "services":
        disallowed |= {m for m in app_imports if within(m, {"app.services"})}
    frameworks = {
        m for m in imports if within(m, FORBIDDEN_THIRD_PARTY.get(layer, set()))
    }
    assert disallowed == set()
    assert frameworks == set()


@pytest.mark.parametrize("layer", sorted(FORBIDDEN_CALLS))
def test_forbidden_session_calls(layer: str):
    offenders = {
        f"{module_id(path)}: {name}"
        for path in MODULES
        if layer_of(path) == layer
        for name in called_attributes(ast.parse(path.read_text()))
        & FORBIDDEN_CALLS[layer]
    }
    assert offenders == set()


@pytest.mark.parametrize("relative", PURE_MODULES)
def test_pure_core_modules_import_no_frameworks(relative: str):
    imports = imported_modules(ast.parse((APP / relative).read_text()))
    assert {m for m in imports if within(m, FRAMEWORKS)} == set()
