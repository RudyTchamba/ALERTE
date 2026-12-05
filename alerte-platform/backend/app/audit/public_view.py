"""Vue PUBLIQUE du registre : ce qu'un jeton « public seulement » (observateur — son QR est partagé —, joueur non lié à un
exercice et un siège) peut lire d'un événement `visibility=public`.

Le registre interne n'est JAMAIS modifié (le hash couvre la charge utile complète) : la projection se fait à la SORTIE de l'API
(lecture du registre, flux SSE, liste des décisions). Liste blanche stricte par type ; tout type inconnu est entièrement masqué
(fail-closed). Les textes libres (titre et corps des injects, justification, options, drapeaux de lacune, auteur, motif d'état, mode de panne
injecté) ne sont jamais montrés au public.
"""
from __future__ import annotations

from typing import Any

from .events import Visibility

REDACTED = "redacted"

_DECISION_KEYS = ("decision_id", "seat_code", "inject_ref", "round", "action_code", "outcome", "confidence", "evidence_tag", "status", "seq")
_BASIS_KEYS = ("chunk_id", "article", "check")
# un inject n'expose au public NI titre, NI corps, NI destinataires, NI étiquettes : seulement qu'un événement existe (référence + rang)
_INJECT_KEYS = ("inject_ref", "seq")
_STATE_KEYS = ("from", "to")


def is_public_only(visibilities: set[str]) -> bool:
    return set(visibilities) == {Visibility.PUBLIC}


def project_decision(d: dict[str, Any]) -> dict[str, Any]:
    out = {k: d.get(k) for k in _DECISION_KEYS if k in d}
    out["legal_basis"] = [{k: b.get(k) for k in _BASIS_KEYS} for b in (d.get("legal_basis") or []) if isinstance(b, dict)]
    out[REDACTED] = True
    return out


def project_payload(event_type: str, payload: dict[str, Any] | None) -> dict[str, Any]:
    p = payload or {}
    if event_type == "DECISION":
        return project_decision(p)
    if event_type == "INJECT":
        return {**{k: p.get(k) for k in _INJECT_KEYS if k in p}, REDACTED: True}  # ni titre, ni corps, ni fault_mode, ni surprise
    if event_type == "STATE":
        return {**{k: p.get(k) for k in _STATE_KEYS if k in p}, REDACTED: True}     # ni motif libre
    return {REDACTED: True}


def project_actor(actor: str | None) -> str | None:
    """Un acteur humain (`human:<nom>`) ne révèle jamais son nom au public."""
    if actor and actor.startswith("human:"):
        return "human"
    return actor
