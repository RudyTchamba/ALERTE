"""Inventaire des routes de l'application : (méthode, chemin, rôles exigés) d'après les dépendances RÉELLES de chaque route.

`app.routes` ne liste que des `_IncludedRouter` : on descend dans `original_router` en cumulant les préfixes. Les rôles viennent de la
fermeture de `require_role` (donc de ce que le code applique, pas d'une table recopiée). Une route sans dépendance d'authentification
est « non authentifiée »."""
from __future__ import annotations

from typing import Any

from fastapi.routing import APIRoute, _IncludedRouter

AUTH = "*auth*"          # jeton valide, aucun rôle précis (`current_principal`)


def _roles(dep: Any, acc: list[tuple[str, ...]]) -> None:
    c = dep.call
    q = getattr(c, "__qualname__", "")
    if c is not None and q.endswith("require_role.<locals>._dep"):
        cells = {n: cl.cell_contents for n, cl in zip(c.__code__.co_freevars, c.__closure__, strict=True)}
        acc.append(tuple(cells["roles"]))
    elif c is not None and getattr(c, "__name__", "") == "current_principal":
        acc.append((AUTH,))
    for s in dep.dependencies:
        _roles(s, acc)


def inventory(app: Any) -> dict[tuple[str, str], tuple[str, ...] | None]:
    """{(MÉTHODE, chemin sans /api/v1): rôles autorisés (owner toujours inclus) | None si non authentifiée}."""
    out: dict[tuple[str, str], tuple[str, ...] | None] = {}

    def add(path: str, route: APIRoute) -> None:
        acc: list[tuple[str, ...]] = []
        _roles(route.dependant, acc)
        specific = [a for a in acc if a != (AUTH,)]
        if specific:
            roles: tuple[str, ...] | None = tuple(sorted({"owner", *specific[0]}))
        elif acc:
            roles = ("owner",)          # `require_role()` sans rôle : propriétaire seul
        else:
            roles = None
        for m in route.methods - {"HEAD", "OPTIONS"}:
            out[(m, path.removeprefix("/api/v1"))] = roles

    def walk(router: Any, prefix: str) -> None:
        for r in router.routes:
            if isinstance(r, _IncludedRouter):
                walk(r.original_router, prefix + (r.include_context.prefix or ""))
            elif isinstance(r, APIRoute):
                add(prefix + r.path, r)

    for r in app.routes:
        if isinstance(r, _IncludedRouter):
            walk(r.original_router, r.include_context.prefix or "")
        elif isinstance(r, APIRoute):
            add(r.path, r)
    return out
