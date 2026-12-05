"""Cas d'usage du module workspaces. Toute requête est filtrée par `workspace_id` (isolation)."""
from __future__ import annotations

import datetime as dt
import re
import unicodedata
from collections.abc import Callable
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.auth import Principal
from ..core.db import utcnow
from ..core.errors import Conflict, Forbidden, NotFound, Unprocessable
from ..core.security import generate_token, hash_token
from .models import AccessToken, Country, Institution, Workspace
from .schemas import CountryCreate, CountryUpdate, InstitutionCreate, InstitutionUpdate, TokenCreate

# Garde de référence : un objet utilisé par un exercice lancé ne peut qu'être archivé (jamais supprimé).
ReferenceGuard = Callable[[Session, str, str], bool]  # (session, kind, id) -> est référencé
_guards: list[ReferenceGuard] = []


def register_reference_guard(fn: ReferenceGuard) -> None:
    if fn not in _guards:
        _guards.append(fn)


def is_referenced(session: Session, kind: str, obj_id: str) -> bool:
    return any(g(session, kind, obj_id) for g in _guards)


def slugify(name: str) -> str:
    norm = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", norm).strip("-")
    return slug[:80] or "espace"


# --------------------------------------------------------------------------- espaces / jetons

def workspace_count(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(Workspace)) or 0


def create_workspace(session: Session, name: str, slug: str | None) -> tuple[Workspace, str]:
    base = slug or slugify(name)
    candidate, n = base, 1
    while session.scalar(select(Workspace.id).where(Workspace.slug == candidate)):
        n += 1
        candidate = f"{base}-{n}"[:100]
    ws = Workspace(name=name, slug=candidate)
    session.add(ws)
    session.flush()
    plain, h = generate_token("own")
    session.add(AccessToken(workspace_id=ws.id, role="owner", label="Owner", token_hash=h))
    session.flush()
    return ws, plain


MAX_TOKEN_DEPTH = 8  # profondeur maximale d'une chaîne de jetons (créateur → créé → …) ; au-delà : création refusée / jeton mort
# rôles qu'un jeton peut déléguer : jamais plus de pouvoirs que les siens (le facilitateur n'a pas les routes réservées à l'auditeur)
_CHILD_ROLES: dict[str, tuple[str, ...]] = {"owner": ("owner", "facilitator", "player", "observer", "auditor"),
                                            "facilitator": ("facilitator", "player", "observer")}
_SCOPED_ROLES = ("observer", "player")  # ces rôles n'ont de sens que LIÉS à un exercice


def _expired(row: AccessToken, now: dt.datetime) -> bool:
    exp = row.expires_at
    if exp is None:
        return False
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=dt.UTC)
    return exp <= now


def _ancestors(session: Session, row: AccessToken) -> list[AccessToken] | None:
    """Ascendants du jeton (parent d'abord). None = chaîne INVALIDE (parent introuvable, cycle ou trop profonde) ⇒ jeton mort."""
    out: list[AccessToken] = []
    seen = {row.id}
    pid = row.parent_token_id
    while pid:
        if pid in seen or len(out) >= MAX_TOKEN_DEPTH:
            return None
        parent = session.get(AccessToken, pid)
        if parent is None:
            return None
        seen.add(pid)
        out.append(parent)
        pid = parent.parent_token_id
    return out


def _chain_alive(session: Session, row: AccessToken, now: dt.datetime) -> bool:
    """Un jeton est vivant ssi lui ET tous ses ascendants sont non révoqués et non expirés. Parent NULL (racine ou jeton antérieur à
    la filiation) : seule sa propre ligne compte (comportement historique)."""
    if row.revoked_at is not None or _expired(row, now):
        return False
    chain = _ancestors(session, row)
    return chain is not None and all(a.revoked_at is None and not _expired(a, now) for a in chain)


def resolve_principal(session: Session, plain: str) -> Principal | None:
    row = session.scalar(select(AccessToken).where(AccessToken.token_hash == hash_token(plain)))
    now = utcnow()
    if row is None or not _chain_alive(session, row, now):
        return None
    ws = session.get(Workspace, row.workspace_id)
    if ws is None or ws.archived_at is not None:
        return None
    return Principal(workspace_id=row.workspace_id, role=row.role, token_id=row.id, label=row.label,
                     exercise_id=row.exercise_id, seat_id=row.seat_id)


def get_workspace(session: Session, workspace_id: str) -> Workspace:
    ws = session.get(Workspace, workspace_id)
    if ws is None:
        raise NotFound("workspace not found")
    return ws


def create_token(session: Session, p: Principal, data: TokenCreate, exercise_guard: Any = None) -> tuple[str, AccessToken]:
    """Un jeton ne peut jamais en créer un plus puissant que lui : pas de propriétaire sauf par un propriétaire ; un jeton
    LIÉ à un exercice ne crée que des jetons liés au MÊME exercice (jamais un jeton d'espace) ; un exercice nommé doit
    appartenir à l'espace (garde de la simulation, imposée par la route HTTP : fail-closed si elle manque)."""
    if data.role == "owner" and p.role != "owner":
        raise Forbidden("only an owner can create an owner token")
    if data.role not in _CHILD_ROLES.get(p.role, ()):
        raise Forbidden("a token cannot delegate a role beyond its own", code="token.role_exceeds_parent",
                        details={"role": data.role})
    exercise_id = data.exercise_id
    if p.exercise_id:
        if exercise_id is not None and exercise_id != p.exercise_id:
            raise Forbidden("token bound to another exercise", code="workspace.forbidden")
        exercise_id = p.exercise_id
    if data.role in _SCOPED_ROLES and not exercise_id:  # jamais de jeton public/joueur « d'espace » : il ne servirait qu'à lire hors exercice
        raise Unprocessable(f"a {data.role} token must be bound to an exercise", code="token.exercise_required")
    if data.seat_id and not exercise_id:
        raise Unprocessable("a seat token must be bound to an exercise", code="token.seat_requires_exercise")
    if exercise_id and exercise_guard is not None:  # appelants internes (CLI, invitation de siège) : exercice déjà validé
        exercise_guard(session, p, exercise_id)  # NotFound hors espace
    plain, h = generate_token(data.role[:3])
    expires = utcnow() + dt.timedelta(hours=data.expires_in_hours) if data.expires_in_hours else None
    parent = session.get(AccessToken, p.token_id) if p.token_id and p.token_id != "-" else None
    if parent is not None:
        chain = _ancestors(session, parent)
        if chain is None or len(chain) + 1 >= MAX_TOKEN_DEPTH:
            raise Unprocessable("token chain too deep", code="token.chain_too_deep")
    if parent is not None and parent.expires_at is not None:  # un jeton ne survit jamais à celui qui l'a créé
        pexp = parent.expires_at if parent.expires_at.tzinfo else parent.expires_at.replace(tzinfo=dt.UTC)
        expires = pexp if expires is None else min(expires, pexp)
    row = AccessToken(workspace_id=p.workspace_id, role=data.role, label=data.label, token_hash=h,
                      exercise_id=exercise_id, seat_id=data.seat_id, expires_at=expires,
                      # un jeton owner est toujours une RACINE (rotation possible : révoquer l'ancien owner ne tue pas le nouveau)
                      parent_token_id=None if data.role == "owner" or parent is None else parent.id)
    session.add(row)
    session.flush()
    return plain, row


def list_tokens(session: Session, workspace_id: str) -> list[AccessToken]:
    return list(session.scalars(select(AccessToken).where(AccessToken.workspace_id == workspace_id)
                                .order_by(AccessToken.created_at.desc())))


def token_is_live(session: Session, token_id: str) -> bool:
    """Le jeton d'accès à l'origine d'un flux est-il encore valide (lui ET toute sa chaîne d'ascendants : non révoqués, non expirés) ?
    Contrôlé à CHAQUE lecture : révoquer un jeton (ou son parent) ferme ses flux ouverts. `-` = flux sans jeton d'origine (CLI).
    Un identifiant INCONNU est mort (fail-closed)."""
    if token_id == "-":
        return True
    row = session.get(AccessToken, token_id)
    return row is not None and _chain_alive(session, row, utcnow())


def revoke_token(session: Session, p: Principal, token_id: str) -> None:
    row = session.scalar(select(AccessToken).where(AccessToken.id == token_id, AccessToken.workspace_id == p.workspace_id))
    if row is None:
        raise NotFound("token not found")
    if row.id == p.token_id:
        raise Conflict("cannot revoke the token used for this request", code="token.self_revoke")
    if row.role == "owner" and p.role != "owner":
        raise Forbidden("only an owner can revoke an owner token", code="workspace.forbidden")
    if p.exercise_id and row.exercise_id != p.exercise_id:
        raise Forbidden("token bound to another exercise", code="workspace.forbidden")
    me = session.get(AccessToken, p.token_id) if p.token_id and p.token_id != "-" else None
    if me is not None and row.id in {a.id for a in (_ancestors(session, me) or [])}:  # révoquer son ascendant tuerait sa propre branche
        raise Conflict("cannot revoke an ancestor of the token used for this request", code="token.revokes_own_ancestor")
    row.revoked_at = utcnow()


# --------------------------------------------------------------------------- pays

def _get_country(session: Session, workspace_id: str, country_id: str) -> Country:
    row = session.scalar(select(Country).where(Country.id == country_id, Country.workspace_id == workspace_id))
    if row is None:
        raise NotFound("country not found")
    return row


def list_countries(session: Session, workspace_id: str, include_archived: bool = False) -> list[Country]:
    q = select(Country).where(Country.workspace_id == workspace_id).order_by(Country.name)
    if not include_archived:
        q = q.where(Country.archived_at.is_(None))
    return list(session.scalars(q))


def create_country(session: Session, workspace_id: str, data: CountryCreate) -> Country:
    row = Country(workspace_id=workspace_id, name=data.name, iso2=(data.iso2 or None) and data.iso2.upper(),
                  languages=data.languages, notes=data.notes)
    session.add(row)
    try:
        session.flush()
    except IntegrityError as exc:
        raise Conflict("a country with this name already exists in the workspace", code="country.duplicate") from exc
    return row


def get_country(session: Session, workspace_id: str, country_id: str) -> Country:
    return _get_country(session, workspace_id, country_id)


def update_country(session: Session, workspace_id: str, country_id: str, data: CountryUpdate) -> Country:
    row = _get_country(session, workspace_id, country_id)
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(row, k, v.upper() if k == "iso2" and v else v)
    session.flush()
    return row


def archive_country(session: Session, workspace_id: str, country_id: str) -> Country:
    row = _get_country(session, workspace_id, country_id)
    row.archived_at = utcnow()
    return row


def delete_country(session: Session, workspace_id: str, country_id: str) -> None:
    row = _get_country(session, workspace_id, country_id)
    in_use = session.scalar(select(func.count()).select_from(Institution)
                            .where(Institution.workspace_id == workspace_id, Institution.country_id == country_id))
    if in_use or is_referenced(session, "country", country_id):
        raise Conflict("this country is in use: archive it instead of deleting it", code="country.in_use")
    session.delete(row)


# --------------------------------------------------------------------------- institutions

def _get_institution(session: Session, workspace_id: str, institution_id: str) -> Institution:
    row = session.scalar(select(Institution).where(Institution.id == institution_id,
                                                   Institution.workspace_id == workspace_id))
    if row is None:
        raise NotFound("institution not found")
    return row


def list_institutions(session: Session, workspace_id: str, country_id: str | None = None,
                      include_archived: bool = False) -> list[Institution]:
    q = select(Institution).where(Institution.workspace_id == workspace_id).order_by(Institution.code)
    if country_id:
        q = q.where(Institution.country_id == country_id)
    if not include_archived:
        q = q.where(Institution.archived_at.is_(None))
    return list(session.scalars(q))


def create_institution(session: Session, workspace_id: str, data: InstitutionCreate) -> Institution:
    if data.country_id:
        _get_country(session, workspace_id, data.country_id)  # le pays doit appartenir au même espace
    row = Institution(workspace_id=workspace_id, **data.model_dump())
    session.add(row)
    try:
        session.flush()
    except IntegrityError as exc:
        raise Conflict("an institution with this code already exists in the workspace", code="institution.duplicate") from exc
    return row


def get_institution(session: Session, workspace_id: str, institution_id: str) -> Institution:
    return _get_institution(session, workspace_id, institution_id)


def update_institution(session: Session, workspace_id: str, institution_id: str, data: InstitutionUpdate) -> Institution:
    row = _get_institution(session, workspace_id, institution_id)
    changes: dict[str, Any] = data.model_dump(exclude_unset=True)
    if changes.get("country_id"):
        _get_country(session, workspace_id, changes["country_id"])
    for k, v in changes.items():
        setattr(row, k, v)
    session.flush()
    return row


def archive_institution(session: Session, workspace_id: str, institution_id: str) -> Institution:
    row = _get_institution(session, workspace_id, institution_id)
    row.archived_at = utcnow()
    return row


def delete_institution(session: Session, workspace_id: str, institution_id: str) -> None:
    row = _get_institution(session, workspace_id, institution_id)
    if is_referenced(session, "institution", institution_id):
        raise Conflict("this institution is in use: archive it instead of deleting it", code="institution.in_use")
    session.delete(row)
