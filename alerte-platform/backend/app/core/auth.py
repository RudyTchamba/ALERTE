"""Authentification par jetons porteurs à rôle (architecture V1).

Rôles : `owner` (tout dans l'espace), `facilitator`, `player` (un siège), `observer` (lecture), `auditor`.
Le jeton n'est jamais stocké en clair ; il porte un rôle et une portée (espace, éventuellement exercice/siège).
Le flux SSE utilise un jeton de flux à usage unique de courte durée (module simulation).
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from .context import AppContext, get_ctx, get_session
from .errors import Forbidden, Unauthorized

ROLES = ("owner", "facilitator", "player", "observer", "auditor")


@dataclass(frozen=True)
class Principal:
    workspace_id: str
    role: str
    token_id: str
    label: str | None = None
    exercise_id: str | None = None
    seat_id: str | None = None

    def has_role(self, *roles: str) -> bool:
        return self.role == "owner" or self.role in roles

    @property
    def is_exercise_bound(self) -> bool:
        return bool(self.exercise_id)

    @property
    def is_scope_missing(self) -> bool:
        """Jeton observateur/joueur NON lié à un exercice : sans portée, il n'a droit à rien (anciens jetons conservés mais inertes)."""
        return self.role in ("observer", "player") and not self.exercise_id

    def ensure_exercise(self, exercise_id: str | None) -> None:
        """Isolation par exercice, FAIL-CLOSED (aucun service à enregistrer, donc rien à oublier) : un jeton lié à un
        exercice ne touche qu'à cet exercice. Un objet SANS exercice (ex. rapport importé) est refusé à un jeton lié.
        Un jeton non lié (propriétaire, facilitateur d'espace) n'est pas restreint ici : l'espace reste la frontière."""
        if self.is_scope_missing:
            raise Forbidden("this token is not bound to an exercise", code="token.exercise_required")
        if self.exercise_id and self.exercise_id != exercise_id:
            raise Forbidden("token bound to another exercise", code="workspace.forbidden")

    def exercise_filter(self, requested: str | None) -> str | None:
        """Filtre d'exercice effectif d'une LISTE : un jeton lié est forcé sur son exercice ; demander un autre est refusé."""
        if self.exercise_id:
            self.ensure_exercise(requested if requested is not None else self.exercise_id)
            return self.exercise_id
        return requested


def _bearer(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip() or None
    return None


def current_principal(request: Request, session: Session = Depends(get_session),
                      ctx: AppContext = Depends(get_ctx)) -> Principal:
    token = _bearer(request)
    if not token:
        raise Unauthorized("access token missing", code="auth.missing_token")
    if ctx.principal_resolver is None:  # pragma: no cover - configuration
        raise RuntimeError("principal_resolver not registered")
    principal = ctx.principal_resolver(session, token)
    if principal is None:
        raise Unauthorized("invalid, expired or revoked token", code="auth.invalid_token")
    if principal.is_scope_missing:  # refus CENTRAL, fail-closed : couvre toute route présente ou future (pas seulement celles qui gardent l'exercice)
        raise Forbidden("this token is not bound to an exercise", code="token.exercise_required")
    return principal


def require_role(*roles: str) -> Callable[..., Principal]:
    """Dépendance FastAPI : `Depends(require_role("facilitator"))` ; `owner` est toujours autorisé."""
    for r in roles:
        if r not in ROLES:
            raise ValueError(f"unknown role: {r}")

    def _dep(principal: Principal = Depends(current_principal)) -> Principal:
        if not principal.has_role(*roles):
            raise Forbidden("insufficient role", code="workspace.forbidden", details={"required": list(roles)})
        return principal

    return _dep
