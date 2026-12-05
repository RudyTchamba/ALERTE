"""Garde-fous d'architecture de `audit/timeline.py` : module PUR, lecture seule, sans dépendance applicative.

Doc 05 §5.3 : `audit` ne dépend que de `core` ; ici le module est plus strict (bibliothèque standard seulement). Le test d'import
global `tests/architecture/test_imports.py` n'existe pas encore : ce fichier couvre le nouveau module."""
from __future__ import annotations

import ast
import pathlib

TIMELINE = pathlib.Path(__file__).resolve().parents[2] / "app" / "audit" / "timeline.py"
STDLIB_ALLOWED = {"__future__", "unicodedata", "collections.abc", "typing"}
FORBIDDEN_NAMES = {"datetime", "time", "random", "uuid", "os", "sys", "socket", "requests", "httpx", "sqlalchemy", "open", "print",
                   "eval", "exec", "__import__", "input", "environ"}


def _tree() -> ast.Module:
    return ast.parse(TIMELINE.read_text(encoding="utf-8"))


def test_imports_are_standard_library_only():
    mods = set()
    for node in ast.walk(_tree()):
        if isinstance(node, ast.Import):
            mods |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, "import relatif interdit (aucun import `app.*`)"
            mods.add(node.module or "")
    assert mods <= STDLIB_ALLOWED, mods - STDLIB_ALLOWED
    assert not any(m == "app" or m.startswith("app.") for m in mods)


def test_no_io_clock_randomness_or_context_access():
    names = {n.id for n in ast.walk(_tree()) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(_tree()) if isinstance(n, ast.Attribute)}
    assert not (names & FORBIDDEN_NAMES), names & FORBIDDEN_NAMES
    # le docstring du module cite des termes interdits pour les exclure ; on contrôle donc les chaînes de CODE (hors docstring)
    tree = _tree()
    doc = tree.body[0].value
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node is not doc:
            for bad in ("expected_gap_key", "eval_fixture", "evaluation.fixtures"):
                assert bad not in node.value, bad
    assert not (names & {"expected_gap_key", "eval_fixture"})


def test_public_surface_is_pure_functions_and_constants_only():
    kinds = {type(n).__name__ for n in _tree().body}
    assert "ClassDef" not in kinds           # pas d'état, pas de service
    funcs = {n.name for n in _tree().body if isinstance(n, ast.FunctionDef)}
    assert "build_timeline" in funcs


def test_no_other_module_of_the_simulation_or_agents_imports_the_timeline():
    """La chronologie n'alimente jamais le runtime : ni `simulation`, ni `agents`, ni `gaps` ne la lisent (circularité)."""
    app = TIMELINE.parents[1]
    offenders = []
    for pkg in ("simulation", "agents", "gaps"):
        for path in (app / pkg).rglob("*.py"):
            if "audit.timeline" in path.read_text(encoding="utf-8") or "import timeline" in path.read_text(encoding="utf-8"):
                offenders.append(str(path.relative_to(app)))
    assert offenders == []
