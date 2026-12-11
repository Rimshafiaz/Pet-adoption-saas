import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app"

ALLOWED_APP_IMPORTS = {
    "domain": set(),
    "application": {"app.domain"},
    "infrastructure": {"app.domain", "app.application"},
    "api": {"app.domain", "app.application"},
    "main": {"app.api", "app.infrastructure"},
}

INFRASTRUCTURE_WIRING = {"api/dependencies.py", "api/auth.py"}

FRAMEWORKS = {
    "fastapi",
    "starlette",
    "sqlalchemy",
    "psycopg",
    "pydantic",
    "pydantic_settings",
    "jwt",
    "cloudinary",
}

FORBIDDEN_THIRD_PARTY = {
    "domain": FRAMEWORKS,
    "application": {
        "fastapi",
        "starlette",
        "sqlalchemy",
        "psycopg",
        "jwt",
        "cloudinary",
    },
    "infrastructure": {"fastapi", "starlette"},
    "api": {"psycopg"},
}

SESSION_CALLS = {
    "commit",
    "rollback",
    "flush",
    "refresh",
    "execute",
    "scalar",
    "scalars",
}


def layer_of(path: Path) -> str:
    relative = path.relative_to(APP)
    return relative.parts[0] if len(relative.parts) > 1 else relative.stem


def module_id(path: Path) -> str:
    return str(path.relative_to(APP))


def imported_modules(tree: ast.Module) -> set[str]:
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
            if node.module == "app" or node.module.startswith("app."):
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


def parsed(path: Path) -> ast.Module:
    return ast.parse(path.read_text())


MODULES = sorted(path for path in APP.rglob("*.py") if path.name != "__init__.py")


def modules_in(*parts: str) -> list[Path]:
    return [
        path for path in MODULES if path.relative_to(APP).parts[: len(parts)] == parts
    ]


def test_every_module_belongs_to_a_known_layer():
    unknown = [module_id(p) for p in MODULES if layer_of(p) not in ALLOWED_APP_IMPORTS]
    assert unknown == []


@pytest.mark.parametrize("path", MODULES, ids=module_id)
def test_imports_point_inwards(path: Path):
    layer = layer_of(path)
    allowed = ALLOWED_APP_IMPORTS[layer] | {f"app.{layer}"}
    if module_id(path) in INFRASTRUCTURE_WIRING:
        allowed |= {"app.infrastructure"}
    imports = imported_modules(parsed(path))
    app_imports = {m for m in imports if m == "app" or m.startswith("app.")}

    assert {m for m in app_imports if not within(m, allowed)} == set()
    assert {
        m for m in imports if within(m, FORBIDDEN_THIRD_PARTY.get(layer, set()))
    } == set()


@pytest.mark.parametrize("path", modules_in("application", "services"), ids=module_id)
def test_application_services_do_not_depend_on_each_other(path: Path):
    imports = imported_modules(parsed(path))
    assert {m for m in imports if within(m, {"app.application.services"})} == set()


@pytest.mark.parametrize("path", modules_in("api", "routers"), ids=module_id)
def test_routers_stay_thin(path: Path):
    tree = parsed(path)
    imports = imported_modules(tree)
    assert {
        m for m in imports if within(m, {"sqlalchemy", "app.infrastructure"})
    } == set()
    assert called_attributes(tree) & SESSION_CALLS == set()


@pytest.mark.parametrize(
    "path", modules_in("infrastructure", "persistence"), ids=module_id
)
def test_persistence_never_ends_transactions(path: Path):
    assert called_attributes(parsed(path)) & {"commit", "rollback"} == set()


def test_main_only_composes_the_outer_rings():
    imports = imported_modules(parsed(APP / "main.py"))
    app_imports = {m for m in imports if m.startswith("app.")}
    assert app_imports
    assert {
        m for m in app_imports if not within(m, {"app.api", "app.infrastructure"})
    } == set()
