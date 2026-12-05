"""Chronologie des décisions : projection PURE du ledger (exigence R-24 : « qui a décidé quoi, quand, sur quelle base »).

Contrat
-------
* Fonction pure : aucune base, aucun contexte d'application, aucun réseau, aucun modèle, aucune horloge, aucun import `app.*`
  (seule dépendance : la bibliothèque standard). Événements et snapshot sont des données DÉJÀ LUES par l'appelant.
* Le ledger reste la source de vérité. La chronologie n'est ni une preuve, ni un constat, ni une lacune : aucune gravité, aucune
  confiance, aucun statut de validation. Elle ne conclut rien sur le fonctionnement d'une institution.
* Ordre canonique = `seq` du ledger. Les structures de sortie sont des listes triées explicitement et des dicts à ordre de clés
  fixe ; les `set` internes ne servent qu'à tester l'appartenance et ne sont jamais itérés pour produire la sortie.
* Rien n'est inventé : une valeur absente reste `None` ; le contrôleur vaut `unknown` quand aucune source enregistrée ne le dit.
  Les valeurs énumérées (statut, auteur, issue...) passent par une liste blanche : toute autre valeur devient `other` (une valeur
  libre pourrait contenir un nom de personne).
* Jamais exposés : prompts, réponses de modèle, passages RAG, corps de messages, justifications (`rationale`), options, citations
  textuelles (`quote`), messages d'erreur, `actor` (contient le nom d'une personne), `human_name`, `args` de commande.
* Toute chaîne issue d'un payload est NON FIABLE (écrite par un agent, un humain, un auteur de scénario) : nettoyée (contrôles et
  caractères de formatage bidirectionnel retirés, espaces normalisés, longueur bornée, coupée AVANT nettoyage pour borner le coût)
  mais JAMAIS échappée ici : chaque renderer doit échapper TOUS les champs de `fields`/`untrusted_text`/`seats`.
* Les listes sont bornées avec un compteur `*_total` : rien n'est tronqué en silence.
* Bornes : seuls les événements `seq <= min(as_of_seq, tête vérifiée)` sont projetés. Si la vérification de la chaîne a échoué, seul
  le préfixe `seq < first_bad_seq` est conservé, avec un statut explicite ; un échec d'ancre ou de signature ne laisse rien.
* Les événements d'autres types que `EVENT_TYPES` sont ignorés (seuls leur `seq` et leur `type` sont lus pour les compteurs).
* La projection dépend de `unicodedata` (catégories de caractères) : une autre version de Python peut classer autrement un
  caractère récent ; le texte nettoyé n'est donc reproductible qu'à version de Python identique.
* `build_timeline` ne lève pas : en cas d'erreur interne imprévue, il renvoie un statut `unavailable` avec la raison
  `projection_error` (visible dans le rapport), jamais une chronologie vide présentée comme complète.
"""
from __future__ import annotations

import unicodedata
from collections.abc import Mapping, Sequence
from typing import Any

TIMELINE_VERSION = "timeline-1.1"      # 1.1 : sélection équilibrée au-delà du plafond (policy balanced-2), source_error, omitted_refs

# Types dont le lecteur doit fournir les enregistrements (liste blanche). CITATION_CHECK n'est pas une entrée : il enrichit la
# décision liée. TOOL_CALL, LLM_CALL, RETRIEVAL, GAP, SNAPSHOT ne sont jamais demandés ni projetés.
EVENT_TYPES = ("INJECT", "BOARD", "DECISION", "CITATION_CHECK", "SEAT", "HUMAN", "ERROR", "STATE", "CORRECTION", "FACILITATOR")
ENTRY_KINDS = ("INJECT", "BOARD", "DECISION", "SEAT", "HUMAN", "ERROR", "STATE", "CORRECTION", "FACILITATOR")

MAX_ENTRIES = 2000          # plafond d'entrées conservées ; au-delà, sélection déterministe ÉQUILIBRÉE (jamais un simple préfixe), visible
POLICY_ALL = "all"          # aucune troncature : toutes les entrées
POLICY_BALANCED = "balanced-2"
MAX_RANGES = 50             # plages omises / groupes listés dans `truncation` (le total est toujours donné)
SOURCE_ERRORS = ("source_changed", "source_read_failed")
ACTION_LIMIT = 200          # `action` d'une décision, titre d'inject
ARTICLE_LIMIT = 80
CODE_LIMIT = 80             # identifiants et codes
TIME_LIMIT = 40
REASON_LIMIT = 160
MAX_TAGS = 10
MAX_RECIPIENTS = 200
MAX_LEGAL_BASIS = 20
MAX_REFS = 50               # liens `linked_replies`, `citation_checks`, `corrected_by` par entrée
MAX_SEATS = 500
INT_LIMIT = 2 ** 53         # au-delà : non conforme (sérialisation JSON et lecture sûres)

CONTROLLERS = ("agent", "human", "scripted")
COMMANDS = ("start", "pause", "resume", "step", "speed", "stop", "surprise", "seat_switch", "correction")  # simulation/states.py
STATUSES = ("recorded", "not_verified", "not_recorded")
AUTHORS = ("agent", "human", "fallback")
OUTCOMES = ("act", "decline", "refer", "no_legal_basis_found")
CONFIDENCES = ("low", "medium", "high")
MSG_TYPES = ("INFO", "REQUEST", "DECISION", "OBJECTION", "GAP_FLAG")
REPLY_STATUSES = ("accepted", "refused", "not_our_role")
CHECKS = ("pass", "fail")
CHECK_REASONS = ("ok", "unknown_chunk", "out_of_scope", "not_in_retrieval_set", "retrieved_not_presented", "article_to_confirm",
                 "article_mismatch", "quote_too_short", "quote_not_prose", "quote_not_in_chunk", "quote_not_in_presented_text",
                 "document_replaced")
EXERCISE_STATES = ("draft", "ready", "running", "paused", "interrupted", "completed", "stopped", "archived")
HUMAN_TASK_KINDS = ("task_opened", "expired", "submitted")
HUMAN_FALLBACKS = ("agent_takeover", "skip")
SEAT_REASON_CODES = ("seat_switch", "deadline_expired")

STATUS_AVAILABLE = "available"
STATUS_UNAVAILABLE = "unavailable"
STATUS_UNVERIFIED = "unverified"
STATUS_PARTIAL = "unverified_partial"
STATUS_INCONSISTENT = "inconsistent"

# Faits que le ledger N'ENREGISTRE PAS (constatés dans le moteur) : la chronologie ne peut donc pas les montrer.
UNRECORDED_NOTES = ("human_step_skip", "human_task_cancelled", "rejected_command", "rejected_human_decision",
                    "ask_legal_answer_checks")

_KEEP_FORMAT = frozenset({"‌", "‍"})   # ZWNJ / ZWJ : nécessaires à l'écriture de plusieurs langues (persan...)


# --------------------------------------------------------------------------- nettoyage des valeurs non fiables
def sanitize(value: Any, limit: int | None = None) -> str:
    """Texte nettoyé : contrôles et espaces -> espace simple ; formatage Unicode (dont bidi) retiré sauf ZWNJ/ZWJ ; substituts et
    usage privé retirés ; espaces normalisés. La valeur est d'abord coupée à `4 * limit` points de code (coût borné). Non-texte -> ''."""
    if not isinstance(value, str):
        return ""
    if limit is not None:
        value = value[:limit * 4 + 8]
    out: list[str] = []
    for ch in value:
        cat = unicodedata.category(ch)
        if cat == "Cc" or cat in ("Zs", "Zl", "Zp"):
            out.append(" ")
        elif cat == "Cf":
            if ch in _KEEP_FORMAT:
                out.append(ch)
        elif cat in ("Cs", "Co"):
            continue
        else:
            out.append(ch)
    return " ".join("".join(out).split())


def short(value: Any, limit: int) -> str | None:
    """Texte nettoyé et borné (en points de code) ; None si vide ou non textuel."""
    text = sanitize(value, limit)[:limit].strip()
    return text or None


def untrusted(value: Any, limit: int) -> dict[str, Any] | None:
    """Texte libre non fiable : {text, truncated, original_length} ; `original_length` = longueur de la chaîne BRUTE ; None si vide."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = sanitize(value, limit)[:limit].strip()
    if not text:    # la valeur existait mais ne contenait que des blancs/caractères de formatage dans sa partie lue : signalé, jamais effacé
        return {"text": "", "truncated": True, "original_length": len(value)}
    return {"text": text, "truncated": len(sanitize(value, limit)) > limit or len(value) > limit * 4 + 8, "original_length": len(value)}


def _int(value: Any) -> int | None:
    return value if type(value) is int and abs(value) < INT_LIMIT else None  # noqa: E721 - exclut bool et les entiers géants


def _bool(value: Any) -> bool | None:
    return value if isinstance(value, bool) else None


def _controller(value: Any) -> str | None:
    return value if isinstance(value, str) and value in CONTROLLERS else None


def _enum(value: Any, allowed: Sequence[str]) -> str | None:
    """Valeur énumérée : None si absente, la valeur si elle est connue, `other` sinon (jamais une chaîne libre)."""
    if not isinstance(value, str) or not value:
        return None
    return value if value in allowed else "other"


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _list(value: Any) -> list[Any]:
    return list(value) if isinstance(value, (list, tuple)) else []


def _capped(values: list[Any], cap: int) -> tuple[list[Any], int]:
    return values[:cap], len(values)


# --------------------------------------------------------------------------- contexte du snapshot
def _seat_context(snapshot: Any) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    """({code: {code, institution, controller, provider}}, {seat_id: code}) tirés du snapshot figé (jamais déduits d'un nom)."""
    snap = _map(snapshot)
    inst: dict[str, str | None] = {}
    for i in _list(snap.get("institutions")):
        if isinstance(i, Mapping) and isinstance(i.get("id"), str) and i["id"] not in inst:
            inst[i["id"]] = short(i.get("code"), CODE_LIMIT)
    seats: dict[str, dict[str, Any]] = {}
    by_id: dict[str, str] = {}
    for s in _list(snap.get("seats"))[:MAX_SEATS]:
        if not isinstance(s, Mapping):
            continue
        code = short(s.get("code"), CODE_LIMIT)
        if not code or code in seats:
            continue
        iid = s.get("institution_id")
        profile = _map(_map(s.get("agent")).get("model_profile"))
        seats[code] = {"code": code, "institution": inst.get(iid) if isinstance(iid, str) else None,
                       "controller": _controller(s.get("controller")), "provider": short(profile.get("provider"), CODE_LIMIT)}
        if isinstance(s.get("seat_id"), str):
            by_id[s["seat_id"]] = code
    return seats, by_id


def _actor_class(actor: Any) -> str | None:
    """Classe de l'acteur enregistré (`human:<nom>` -> human, `seat:<code>` -> agent) SANS jamais conserver le nom."""
    if not isinstance(actor, str):
        return None
    if actor.startswith("human:"):
        return "human"
    if actor.startswith("seat:"):
        return "agent"
    return None


# --------------------------------------------------------------------------- squelette et borne
def _skeleton(*, status: str, reason: str | None, as_of_seq: int | None = None, effective_to_seq: int | None = None,
              head_hash: Any = None, snapshot_sha256: Any = None, ai_mode: Any = None,
              verification: Any = None, seats: Sequence[dict[str, Any]] = (),
              entries: Sequence[dict[str, Any]] = (), links: Sequence[dict[str, Any]] = (),
              truncation: dict[str, Any] | None = None, counts: dict[str, Any] | None = None) -> dict[str, Any]:
    v = _map(verification)
    return {
        "timeline_version": TIMELINE_VERSION, "status": status, "reason": reason,
        "as_of_seq": as_of_seq, "effective_to_seq": effective_to_seq,
        "head_hash": short(head_hash, 128), "snapshot_sha256": short(snapshot_sha256, 128), "ai_mode": short(ai_mode, 32),
        "verification": {"ok": _bool(v.get("ok")), "first_bad_seq": _int(v.get("first_bad_seq")),
                         "reason": short(v.get("reason"), REASON_LIMIT)},
        "truncated": bool((truncation or {}).get("truncated")),
        "truncation": truncation or {"truncated": False, "kept": 0, "omitted": 0, "first_kept_seq": None, "last_kept_seq": None,
                                     "omitted_from_seq": None, "omitted_by_kind": {}, "policy": POLICY_ALL, "cap": None,
                                     "selected_by_rule": {}, "anchors_omitted": 0, "omitted_by_seat": {}, "omitted_by_seat_total": 0,
                                     "omitted_by_inject": {}, "omitted_by_inject_total": 0, "omitted_ranges": [], "omitted_ranges_total": 0},
        "seats": list(seats), "unrecorded_notes": list(UNRECORDED_NOTES),
        "entries": list(entries), "links": list(links),
        "counts": counts or {"candidates": 0, "kept": 0, "omitted": 0, "entries_by_kind": {}, "links": 0, "links_omitted": 0,
                             "corrections_target_not_projected": 0, "beyond_bound": 0, "invalid_events": 0,
                             "unlinked_citation_checks": 0},
    }


def _bound(as_of_seq: Any, verification: Any) -> tuple[int | None, int | None, str, str | None]:
    """(as_of, effective_to, statut, raison). `effective_to` = dernier seq lisible (None : rien n'est lisible)."""
    v = _map(verification)
    as_of = _int(as_of_seq)
    if as_of is None:
        if v.get("ok") is True and v.get("checked") == 0:   # ledger vide mais valide : `Ledger.verify` donne head_seq = None
            as_of = 0
        else:
            return None, None, STATUS_UNAVAILABLE, "no_ledger_head"
    if as_of < 0:
        return None, None, STATUS_UNAVAILABLE, "invalid_bound"
    if not v or v.get("ok") is None:
        return as_of, None, STATUS_UNVERIFIED, "verification_missing"
    if v.get("anchor_mismatch") or v.get("signatures_ok") is False:
        return as_of, None, STATUS_UNVERIFIED, "anchor_or_signature_failure"     # le préfixe lui-même est suspect
    # tête vérifiée : la borne ne peut pas la dépasser (un événement ajouté entre `verify` et la lecture n'est pas vérifié)
    status, reason, upto = STATUS_AVAILABLE, None, as_of
    head = _int(v.get("head_seq"))
    checked = _int(v.get("checked"))
    # tête vérifiée : `head_seq`, sinon `checked` (chaîne contiguë depuis 1 : événements vérifiés = dernier seq). Sans l'un des deux,
    # rien ne prouve jusqu'où le ledger a été vérifié.
    verified_head = head if head is not None else checked
    if v.get("ok") is True:
        if verified_head is None:
            return as_of, None, STATUS_UNVERIFIED, "verification_incomplete"
        if as_of > verified_head:
            upto, status, reason = verified_head, STATUS_PARTIAL, "beyond_verified_head"
        return as_of, upto, status, reason
    if verified_head is not None and as_of > verified_head:
        upto = verified_head
    bad = _int(v.get("first_bad_seq"))
    if bad is None or bad < 1:
        return as_of, None, STATUS_UNVERIFIED, "verification_failed"
    return as_of, min(upto, bad - 1), STATUS_PARTIAL, "verification_failed"


# --------------------------------------------------------------------------- réduction mémoire (équivalente)
_KEEP_KEYS: dict[str, tuple[str, ...]] = {
    "INJECT": ("inject_ref", "seq", "recipients", "tags", "fault_mode", "surprise", "title"),
    "BOARD": ("from", "to", "msg_id", "msg_type", "in_reply_to", "reply_status", "inject_ref", "round"),
    "DECISION": ("decision_id", "seat_code", "inject_ref", "round", "author", "status", "outcome", "action_code", "confidence", "action"),
    "CITATION_CHECK": ("decision_id",),
    "SEAT": ("seat", "from", "to", "reason"),
    "HUMAN": ("seat", "inject_ref", "round", "kind", "fallback"),
    "ERROR": ("seat", "component", "next_action"),
    "STATE": ("from", "to", "reason"),
    "CORRECTION": ("corrects_seq",),
    "FACILITATOR": ("command",),
}


def reduce_event(ev: Any) -> Any:
    """Réduction ÉQUIVALENTE d'un événement : ne conserve que ce que la projection lit (jamais corps de message, justification,
    prompt, args superflus). Le résultat de `build_timeline` est identique sur la liste réduite et sur la liste d'origine
    (testé). Une valeur non exploitable est rendue telle quelle (elle sera comptée invalide comme avant)."""
    if not isinstance(ev, Mapping) or not isinstance(ev.get("type"), str):
        return ev
    kind = ev["type"]
    out: dict[str, Any] = {k: ev.get(k) for k in ("seq", "type", "actor", "seat_id", "sim_time", "real_time")}
    if kind not in EVENT_TYPES:
        return out
    p = _map(ev.get("payload"))
    q: dict[str, Any] = {k: p[k] for k in _KEEP_KEYS.get(kind, ()) if k in p}
    if kind == "DECISION":
        q["rationale"] = "x" if isinstance(p.get("rationale"), str) and p["rationale"].strip() else None   # seule la présence compte
        q["legal_basis"] = [{k: b.get(k) for k in ("chunk_id", "article", "check", "reason")}
                            for b in _list(p.get("legal_basis")) if isinstance(b, Mapping)]
    elif kind == "CITATION_CHECK":
        q["citations"] = [{"pass": c.get("pass")} for c in _list(p.get("citations")) if isinstance(c, Mapping)]
    elif kind == "CORRECTION":
        q["replacement"] = True if p.get("replacement") is not None else None
    elif kind == "FACILITATOR":
        q["args"] = {"extend_budget": _map(p.get("args")).get("extend_budget")}
    out["payload"] = q
    return out


# --------------------------------------------------------------------------- sélection équilibrée (au-delà du plafond)
def _spread(items: Sequence[Any], k: int) -> list[Any]:
    """`k` éléments répartis régulièrement (premier et dernier inclus pour k >= 2), ordre conservé. Déterministe, sans aléa."""
    n = len(items)
    if k <= 0 or n == 0:
        return []
    if k >= n:
        return list(items)
    if k == 1:
        return [items[0]]
    return [items[(i * (n - 1)) // (k - 1)] for i in range(k)]


def _stratified(entries: Sequence[dict[str, Any]], k: int) -> list[dict[str, Any]]:
    """`k` décisions réparties par strate (siège, inject) : au moins une par strate si possible, le reste au prorata (plus grand reste)."""
    if k >= len(entries):
        return list(entries)
    strata: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for e in entries:
        strata.setdefault((e.get("seat") or "", e.get("inject_ref") or ""), []).append(e)
    keys = sorted(strata)
    if k <= 0:
        return []
    if k < len(keys):
        return [strata[key][-1] for key in _spread(keys, k)]            # une place par strate : la position FINALE du siège sur l'inject
    quota = {key: 1 for key in keys}
    extra = k - len(keys)
    total = sum(len(strata[key]) - 1 for key in keys)
    if extra > 0 and total > 0:
        num = {key: extra * (len(strata[key]) - 1) for key in keys}
        for key in keys:
            quota[key] += num[key] // total
        left = k - sum(quota.values())
        for key in sorted(keys, key=lambda x: (-(num[x] % total), x)):
            if left <= 0:
                break
            if quota[key] < len(strata[key]):
                quota[key] += 1
                left -= 1
    return [e for key in keys for e in ([strata[key][-1]] if quota[key] == 1 else _spread(strata[key], quota[key]))]


def _anchor_rank(e: dict[str, Any]) -> int | None:
    """Rang d'un événement SIGNIFICATIF (jamais échantillonné tant que la place le permet) ; None = événement courant.
    0 = correction, erreur ; 1 = structure (inject, état, siège, commande) ; 3 = indices à examiner portés par l'entrée (repli, non vérifié,
    objection, refus) ; 4 = conflit de contrôleur seul (souvent nombreux, donc servi en dernier) : servis APRÈS la structure et les extrêmes par siège."""
    kind, f = e["kind"], e.get("fields") or {}
    if kind in ("CORRECTION", "ERROR"):
        return 0
    if kind in ("SEAT", "FACILITATOR", "STATE", "INJECT"):
        return 1
    if kind == "DECISION" and (f.get("author") == "fallback" or f.get("status") in ("not_verified", "not_recorded")):
        return 3
    if kind == "BOARD" and (f.get("msg_type") in ("OBJECTION", "GAP_FLAG") or f.get("reply_status") in ("refused", "not_our_role")):
        return 3
    if e.get("controller_conflict") is True:
        return 4
    return None


def _select(entries: list[dict[str, Any]], links: list[dict[str, Any]], cap: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Sélection DÉTERMINISTE d'au plus `cap` entrées (politique balanced-2). Retourne (entrées retenues par seq, stats).
    Ordre de priorité : première et dernière entrée (`bounds`, garanties pour cap >= 2) ; corrections et erreurs ; structure (inject, état, siège, commande) ; première et dernière décision de chaque
    siège ; indices à examiner (repli, non vérifié, objection, refus, conflit) ; fenêtres de début et de fin ; puis décisions (par siège et inject),
    messages et tâches humaines au prorata ; fermeture des relations réelles ; reste réparti régulièrement."""
    n = len(entries)
    by_seq = {e["seq"]: e for e in entries}
    chosen: dict[int, str] = {}                       # seq -> règle

    def add(items: Sequence[dict[str, Any]], rule: str, limit: int) -> None:
        for e in items:
            if len(chosen) >= limit:
                return
            chosen.setdefault(e["seq"], rule)

    groups: list[tuple[str, list[dict[str, Any]]]] = [
        ("bounds", [entries[0], entries[-1]] if len(entries) > 1 else list(entries)),      # début et fin de l'exercice : servis EN PREMIER (garantie)
        ("correction_error", [e for e in entries if _anchor_rank(e) == 0]),
        ("structure", [e for e in entries if _anchor_rank(e) == 1]),
    ]
    first_last: dict[str, list[dict[str, Any]]] = {}
    for e in entries:
        if e["kind"] == "DECISION":
            first_last.setdefault(e.get("seat") or "", []).append(e)
    groups.append(("seat_extremes", sorted({x["seq"]: x for lst in first_last.values() for x in (lst[0], lst[-1])}.values(), key=lambda x: x["seq"])))
    groups.append(("to_review", [e for e in entries if _anchor_rank(e) == 3]))
    groups.append(("controller_conflict", [e for e in entries if _anchor_rank(e) == 4]))
    head_n, tail_n = cap // 10, cap // 5
    groups.append(("window", entries[:head_n] + (entries[-tail_n:] if tail_n else [])))
    n_anchor = len({e["seq"] for _rule, group in groups[:6] for e in group})
    # les ancres tiennent dans 70 % du plafond ; si elles débordent, elles passent à 85 % : environ 15 % restent aux entrées courantes (cap >= 7 ; sous ce seuil les ancres peuvent occuper tout le plafond)
    anchors_cap = (cap * 7) // 10 if n_anchor + head_n + tail_n <= (cap * 7) // 10 else (cap * 85) // 100
    anchors_cap = max(anchors_cap, min(cap, 2))                 # au moins la première et la dernière entrée
    for rule, group in groups:
        fresh = [e for e in group if e["seq"] not in chosen]
        room = max(anchors_cap - len(chosen), 0)
        add(fresh if len(fresh) <= room else _spread(fresh, room), rule, anchors_cap)
    anchor_seqs = {e["seq"] for _rule, group in groups[:6] for e in group}      # hors fenêtres de cadrage
    # --- le reste du budget (hors réserve de fermeture) : décisions / messages / tâches humaines au prorata, cascade des parts inutilisées
    reserve = cap // 10
    main = max(cap - len(chosen) - reserve, 0)
    pools = {k: [e for e in entries if e["kind"] == k and e["seq"] not in chosen] for k in ("DECISION", "BOARD", "HUMAN")}
    weights = (("DECISION", 50), ("BOARD", 35), ("HUMAN", 15))
    take = {k: min(len(pools[k]), (main * w) // 100) for k, w in weights}
    spare = main - sum(take.values())
    for k, _w in weights:
        grow = min(spare, len(pools[k]) - take[k])
        take[k] += grow
        spare -= grow
    add(_stratified(pools["DECISION"], take["DECISION"]), "decisions", cap)
    add(_spread(pools["BOARD"], take["BOARD"]), "messages", cap)
    add(_spread(pools["HUMAN"], take["HUMAN"]), "human", cap)
    # --- fermeture : les extrémités RÉELLES (réponse <-> demande, correction <-> cible) des entrées retenues, tant qu'il reste de la place
    adj: dict[int, list[int]] = {}
    for ln in links:
        adj.setdefault(ln["from_seq"], []).append(ln["to_seq"])
        adj.setdefault(ln["to_seq"], []).append(ln["from_seq"])
    for seq in sorted(chosen):
        for other in sorted(adj.get(seq, [])):
            if len(chosen) >= cap:
                break
            if other in by_seq:
                chosen.setdefault(other, "relation")
    # --- capacité résiduelle : répartition régulière des entrées non retenues
    for k in ("DECISION", "BOARD", "HUMAN"):
        free = cap - len(chosen)
        if free <= 0:
            break
        add(_spread([e for e in entries if e["kind"] == k and e["seq"] not in chosen], free), "fill", cap)
    free = cap - len(chosen)
    if free > 0:
        add(_spread([e for e in entries if e["seq"] not in chosen], free), "fill", cap)
    kept = [e for e in entries if e["seq"] in chosen]
    rules: dict[str, int] = {}
    for r in chosen.values():
        rules[r] = rules.get(r, 0) + 1
    return kept, {"selected_by_rule": {k: rules[k] for k in sorted(rules)}, "anchors_omitted": len(anchor_seqs - set(chosen)), "candidates": n}


# --------------------------------------------------------------------------- construction
def build_timeline(events: Sequence[Mapping[str, Any]] | None, snapshot: Mapping[str, Any] | None, as_of_seq: int | None, *,
                   head_hash: str | None = None, snapshot_sha256: str | None = None, ai_mode: str | None = None,
                   verification: Mapping[str, Any] | None = None, max_entries: int = MAX_ENTRIES,
                   source_error: str | None = None) -> dict[str, Any]:
    """Projette les événements du ledger en chronologie. `events` : dicts {seq, type, actor, seat_id, sim_time, real_time,
    payload} (au moins les types de `EVENT_TYPES`). `verification` : résultat de `Ledger.verify` ({ok, first_bad_seq, reason,
    checked, head_seq, anchor_mismatch, signatures_ok}). `source_error` : le lecteur n'a pas pu fournir une lecture cohérente avec la tête
    vérifiée (`source_changed`, `source_read_failed`) -> chronologie indisponible, jamais vide présentée comme complète.
    Renvoie un dict JSON-sérialisable à ordre de clés fixe."""
    try:
        return _build(events, snapshot, as_of_seq, head_hash=head_hash, snapshot_sha256=snapshot_sha256, ai_mode=ai_mode,
                      verification=verification, max_entries=max_entries, source_error=source_error)
    except Exception:  # noqa: BLE001 - jamais de chronologie vide présentée comme complète : l'échec est visible
        return _skeleton(status=STATUS_UNAVAILABLE, reason="projection_error", as_of_seq=_int(as_of_seq), head_hash=head_hash,
                         snapshot_sha256=snapshot_sha256, ai_mode=ai_mode, verification=verification)


def _build(events: Any, snapshot: Any, as_of_seq: Any, *, head_hash: Any, snapshot_sha256: Any, ai_mode: Any,
           verification: Any, max_entries: Any, source_error: Any = None) -> dict[str, Any]:
    if events is None or isinstance(events, (str, bytes, Mapping)) or not hasattr(events, "__iter__"):
        events = None
    as_of, upto, status, reason = _bound(as_of_seq, verification)
    seats_ctx, seat_by_id = _seat_context(snapshot)
    seat_list = [seats_ctx[c] for c in sorted(seats_ctx)]
    common = {"as_of_seq": as_of, "head_hash": head_hash, "snapshot_sha256": snapshot_sha256, "ai_mode": ai_mode,
              "verification": verification, "seats": seat_list}
    if source_error in SOURCE_ERRORS:
        return _skeleton(status=STATUS_UNAVAILABLE, reason=source_error, **common)
    if events is None:
        return _skeleton(status=STATUS_UNAVAILABLE, reason="no_event_source", **common)
    if status == STATUS_UNAVAILABLE:
        return _skeleton(status=STATUS_UNAVAILABLE, reason=reason, **common)
    if upto is None:
        return _skeleton(status=status, reason=reason, **common)

    # --- événements exploitables : seq entier >= 1, <= borne ; doublon = incohérence (la base l'interdit : simple défense)
    valid: list[Mapping[str, Any]] = []
    invalid = beyond = 0
    seen: set[int] = set()
    dup = False
    for ev in events:
        seq = _int(ev.get("seq")) if isinstance(ev, Mapping) else None
        if seq is None or seq < 1 or not isinstance(ev.get("type"), str):
            invalid += 1
            continue
        if seq > upto:
            beyond += 1
            continue
        if seq in seen:
            dup = True
        seen.add(seq)
        if ev["type"] in EVENT_TYPES:
            valid.append(ev)
    if dup:
        return _skeleton(status=STATUS_INCONSISTENT, reason="duplicate_seq", effective_to_seq=upto, **common)
    valid.sort(key=lambda e: e["seq"])

    # --- contrôleur du siège : snapshot, puis changements `seat_switch`. Un SEAT `deadline_expired` écrit par `coord` ne change PAS
    #     le contrôleur : le moteur ne modifie pas Seat.controller (la reprise ne vaut que pour l'activation) ; on le mémorise à part.
    transitions: dict[str, list[tuple[int, str | None, str | None]]] = {}
    takeovers: dict[str, list[int]] = {}
    for ev in valid:
        if ev["type"] != "SEAT":
            continue
        p = _map(ev.get("payload"))
        code, to = short(p.get("seat"), CODE_LIMIT), _controller(p.get("to"))
        if not code:
            continue
        if p.get("reason") == "deadline_expired" and ev.get("actor") == "coord":
            takeovers.setdefault(code, []).append(ev["seq"])
        elif to:
            transitions.setdefault(code, []).append((ev["seq"], to, _controller(p.get("from"))))

    # --- portée d'une reprise : UNE activation. Fenêtre = ]seq de la reprise ; fin], la fin étant le premier événement ultérieur du même
    #     siège qui clôt l'activation (sa première DECISION) ou ouvre une autre situation (changement de contrôleur, nouvel événement
    #     HUMAN autre que `expired`, nouvelle reprise). Un acte d'agent hors fenêtre garde son éventuel conflit.
    windows: dict[str, list[tuple[int, int]]] = {}
    if takeovers:
        decisions_of: dict[str, list[int]] = {}
        human_of: dict[str, list[int]] = {}
        for ev in valid:
            p = _map(ev.get("payload"))
            if ev["type"] == "DECISION":
                c = short(p.get("seat_code"), CODE_LIMIT)
                if c:
                    decisions_of.setdefault(c, []).append(ev["seq"])
            elif ev["type"] == "HUMAN" and p.get("kind") != "expired":
                sid = ev.get("seat_id")
                c = short(p.get("seat"), CODE_LIMIT) or (seat_by_id.get(sid) if isinstance(sid, str) else None)
                if c:
                    human_of.setdefault(c, []).append(ev["seq"])
        for code, starts in takeovers.items():
            for t0 in starts:
                later_decisions = [d for d in decisions_of.get(code, []) if d > t0]
                stops = [d for d in later_decisions[:1]]
                stops += [x for x in human_of.get(code, []) if x > t0]
                stops += [x[0] for x in transitions.get(code, []) if x[0] > t0]
                stops += [x for x in starts if x > t0]
                end = min(stops) if stops else None
                if later_decisions and end is not None and end == later_decisions[0]:
                    windows.setdefault(code, []).append((t0, end))                  # la décision de l'activation reprise est incluse
                else:
                    windows.setdefault(code, []).append((t0, (end - 1) if end is not None else 10**18))

    def in_takeover(code: str | None, seq: int) -> bool:
        return bool(code) and any(a < seq <= b for a, b in windows.get(code or "", []))

    def seat_controller(code: str | None, seq: int) -> tuple[str | None, str]:
        if not code:
            return None, "unknown"
        tr = [t for t in transitions.get(code, []) if t[0] < seq]
        if tr:
            return tr[-1][1], "seat_event"
        initial = _controller(seats_ctx.get(code, {}).get("controller"))
        if initial:
            return initial, "snapshot"
        later = transitions.get(code)
        if later and later[0][2]:
            return later[0][2], "seat_event"   # le `from` du premier changement enregistré
        return None, "unknown"

    # --- index pour les liens
    boards: dict[str, tuple[int, str | None, str | None]] = {}
    for ev in valid:
        if ev["type"] == "BOARD":
            p = _map(ev.get("payload"))
            mid = short(p.get("msg_id"), CODE_LIMIT)
            if mid and mid not in boards:
                boards[mid] = (ev["seq"], _enum(p.get("msg_type"), MSG_TYPES), short(p.get("to"), CODE_LIMIT))
    replies: dict[str, list[int]] = {}
    checks: dict[str, list[dict[str, int]]] = {}
    unlinked_checks = 0
    decision_ids = {short(_map(e.get("payload")).get("decision_id"), CODE_LIMIT) for e in valid if e["type"] == "DECISION"}
    for ev in valid:
        p = _map(ev.get("payload"))
        if ev["type"] == "BOARD":
            irt = short(p.get("in_reply_to"), CODE_LIMIT)
            if irt and irt in boards and boards[irt][0] < ev["seq"]:
                replies.setdefault(irt, []).append(ev["seq"])
        elif ev["type"] == "CITATION_CHECK":
            did = short(p.get("decision_id"), CODE_LIMIT)
            if not did:
                continue        # contrôle d'une réponse du conseiller (answer_id) : sans décision, jamais présenté ici
            if did not in decision_ids:
                unlinked_checks += 1
                continue
            cites = [c for c in _list(p.get("citations")) if isinstance(c, Mapping)]
            checks.setdefault(did, []).append({"seq": ev["seq"], "total": len(cites),
                                               "passed": sum(1 for c in cites if c.get("pass") is True)})

    entries: list[dict[str, Any]] = []
    links: list[dict[str, Any]] = []
    entry_seqs = {e["seq"] for e in valid if e["type"] in ENTRY_KINDS}
    not_projected = 0
    for ev in valid:
        kind = ev["type"]
        if kind not in ENTRY_KINDS:
            continue
        p = _map(ev.get("payload"))
        seq = ev["seq"]
        seat = inject_ref = rnd = None
        refs: dict[str, Any] = {"seq": seq, "msg_id": None, "decision_id": None}
        fields: dict[str, Any] = {}
        text: dict[str, Any] = {}
        act_ctrl: str | None = None
        act_basis: str | None = None
        has_seat_ctx = False

        if kind == "INJECT":
            inject_ref = short(p.get("inject_ref"), CODE_LIMIT)
            rec_all, tag_all = _list(p.get("recipients")), _list(p.get("tags"))
            fields = {"inject_seq": _int(p.get("seq")),
                      "recipients": [c for c in (short(r, CODE_LIMIT) for r in rec_all[:MAX_RECIPIENTS]) if c],
                      "recipients_total": len(rec_all),
                      "tags": [t for t in (short(x, 40) for x in tag_all[:MAX_TAGS]) if t], "tags_total": len(tag_all),
                      "fault_mode": short(p.get("fault_mode"), 40), "surprise": _bool(p.get("surprise"))}
            title = untrusted(p.get("title"), ACTION_LIMIT)
            if title:
                text["title"] = title
        elif kind == "BOARD":
            seat, has_seat_ctx = short(p.get("from"), CODE_LIMIT), True
            inject_ref, rnd = short(p.get("inject_ref"), CODE_LIMIT), _int(p.get("round"))
            mid = short(p.get("msg_id"), CODE_LIMIT)
            refs["msg_id"] = mid
            mtype = _enum(p.get("msg_type"), MSG_TYPES)
            irt = short(p.get("in_reply_to"), CODE_LIMIT)
            resolved = None if not irt else bool(irt in boards and boards[irt][0] < seq)
            linked, linked_total = _capped(sorted(replies.get(mid or "", [])), MAX_REFS)
            fields = {"to": short(p.get("to"), CODE_LIMIT), "msg_type": mtype, "in_reply_to": irt,
                      "reply_status": _enum(p.get("reply_status"), REPLY_STATUSES), "in_reply_to_resolved": resolved,
                      "linked_replies": linked if mtype == "REQUEST" else None,
                      "linked_replies_total": linked_total if mtype == "REQUEST" else None}
            act_ctrl = _actor_class(ev.get("actor"))
            act_basis = "act_actor" if act_ctrl else None
            if resolved:
                tgt = boards[irt]
                links.append({"kind": "reply", "from_seq": seq, "to_seq": tgt[0], "reply_status": fields["reply_status"],
                              "target_msg_type": tgt[1], "replier_is_addressee": (seat == tgt[2]) if (seat and tgt[2]) else None})
        elif kind == "DECISION":
            seat, has_seat_ctx = short(p.get("seat_code"), CODE_LIMIT), True
            inject_ref, rnd = short(p.get("inject_ref"), CODE_LIMIT), _int(p.get("round"))
            did = short(p.get("decision_id"), CODE_LIMIT)
            refs["decision_id"] = did
            author = _enum(p.get("author"), AUTHORS)
            basis_all = [b for b in _list(p.get("legal_basis")) if isinstance(b, Mapping)]
            basis, basis_total = _capped(basis_all, MAX_LEGAL_BASIS)
            cks, cks_total = _capped(sorted(checks.get(did or "", []), key=lambda c: c["seq"]), MAX_REFS) if did else ([], 0)
            fields = {"status": _enum(p.get("status"), STATUSES), "author": author, "outcome": _enum(p.get("outcome"), OUTCOMES),
                      "action_code": short(p.get("action_code"), CODE_LIMIT), "confidence": _enum(p.get("confidence"), CONFIDENCES),
                      "rationale_present": isinstance(p.get("rationale"), str) and bool(p["rationale"].strip()),
                      "legal_basis": [{"chunk_id": short(b.get("chunk_id"), CODE_LIMIT), "article": short(b.get("article"), ARTICLE_LIMIT),
                                       "check": _enum(b.get("check"), CHECKS), "reason": _enum(b.get("reason"), CHECK_REASONS)}
                                      for b in basis], "legal_basis_total": basis_total,
                      "citation_checks": cks, "citation_checks_total": cks_total}
            action = untrusted(p.get("action"), ACTION_LIMIT)
            if action:
                text["action"] = action
            if author == "human":
                act_ctrl, act_basis = "human", "act_author"
            elif author in ("agent", "fallback"):
                act_ctrl, act_basis = "agent", "act_author"
            else:                                   # auteur absent ou hors liste : la classe de l'acteur enregistré, sinon rien
                act_ctrl = _actor_class(ev.get("actor"))
                act_basis = "act_actor" if act_ctrl else None
        elif kind == "SEAT":
            seat = short(p.get("seat"), CODE_LIMIT)
            takeover = bool(seat) and seq in takeovers.get(seat, [])
            reason_code = ("deadline_expired" if takeover else ("seat_switch" if p.get("reason") == "seat_switch" else None))
            fields = {"from": _controller(p.get("from")), "to": _controller(p.get("to")), "reason_code": reason_code,
                      "changes_seat_controller": (not takeover) and _controller(p.get("to")) is not None}
        elif kind == "HUMAN":
            sid = ev.get("seat_id")
            seat = short(p.get("seat"), CODE_LIMIT) or (seat_by_id.get(sid) if isinstance(sid, str) else None)
            inject_ref, rnd = short(p.get("inject_ref"), CODE_LIMIT), _int(p.get("round"))
            hk = _enum(p.get("kind"), HUMAN_TASK_KINDS)
            fields = {"task_kind": hk, "fallback": _enum(p.get("fallback"), HUMAN_FALLBACKS)}
            if hk == "submitted":
                act_ctrl, act_basis = "human", "act_kind"
        elif kind == "ERROR":
            sid = ev.get("seat_id")
            seat = short(p.get("seat"), CODE_LIMIT) or (seat_by_id.get(sid) if isinstance(sid, str) else None)
            fields = {"component": short(p.get("component"), CODE_LIMIT), "next_action": short(p.get("next_action"), 60)}
        elif kind == "STATE":
            fields = {"from": _enum(p.get("from"), EXERCISE_STATES), "to": _enum(p.get("to"), EXERCISE_STATES),
                      "reason": short(p.get("reason"), 60)}
        elif kind == "CORRECTION":
            target = _int(p.get("corrects_seq"))
            valid_target = target is not None and 1 <= target < seq
            projected = bool(valid_target and target in entry_seqs)
            fields = {"corrects_seq": target if valid_target else None, "has_replacement": p.get("replacement") is not None,
                      "target_valid": valid_target, "target_projected": projected}
            if projected:
                links.append({"kind": "correction", "from_seq": seq, "to_seq": target})
            elif valid_target:
                not_projected += 1
        elif kind == "FACILITATOR":
            cmd = p.get("command") if isinstance(p.get("command"), str) and p.get("command") in COMMANDS else "other"
            ext = _int(_map(p.get("args")).get("extend_budget")) if cmd == "resume" else None
            fields = {"command": cmd, "extend_budget": ext}

        seat_ctrl, seat_basis = (seat_controller(seat, seq) if (seat and kind in ("BOARD", "DECISION", "HUMAN", "ERROR", "SEAT"))
                                 else (None, "unknown"))
        if act_ctrl:
            controller, basis = act_ctrl, act_basis
        elif has_seat_ctx and seat_ctrl:
            controller, basis = seat_ctrl, seat_basis
        elif has_seat_ctx:
            controller, basis = "unknown", "unknown"
        else:
            controller, basis = None, None
        conflict = None
        if act_ctrl and seat_ctrl:
            conflict = (act_ctrl == "human") != (seat_ctrl == "human")
            # reprise normale après échéance d'une tâche humaine : le siège reste `human` mais l'agent joue l'activation
            if conflict and act_ctrl != "human" and in_takeover(seat, seq):
                conflict, basis = False, "deadline_takeover"
        info = seats_ctx.get(seat or "", {})
        entries.append({
            "seq": seq, "kind": kind, "real_time": short(ev.get("real_time"), TIME_LIMIT), "sim_time": short(ev.get("sim_time"), TIME_LIMIT),
            "inject_ref": inject_ref, "round": rnd, "seat": seat, "institution": info.get("institution"),
            "controller_at_act": controller, "controller_basis": basis, "seat_controller": seat_ctrl if seat_ctrl else None,
            "controller_conflict": conflict, "provider": info.get("provider") if has_seat_ctx else None,
            "refs": refs, "fields": fields, "untrusted_text": text, "corrected_by": [], "corrected_by_total": 0})

    # --- corrections : l'entrée visée est marquée (la correction ne la modifie pas)
    by_seq = {e["seq"]: e for e in entries}
    corr_all: dict[int, list[int]] = {}                # TOUTES les corrections par cible (avant plafond d'affichage)
    for ln in links:
        if ln["kind"] == "correction" and ln["to_seq"] in by_seq:
            by_seq[ln["to_seq"]]["corrected_by"].append(ln["from_seq"])
            corr_all.setdefault(ln["to_seq"], []).append(ln["from_seq"])
    for e in entries:
        e["corrected_by"].sort()
        e["corrected_by_total"] = len(e["corrected_by"])
        e["corrected_by"] = e["corrected_by"][:MAX_REFS]

    # --- sélection déterministe : tout si N <= cap ; sinon politique équilibrée (jamais un simple préfixe), toujours visible
    candidates = len(entries)
    cap = max_entries if type(max_entries) is int and max_entries >= 0 else MAX_ENTRIES  # noqa: E721
    if candidates <= cap:
        kept, sel = entries, {"selected_by_rule": {}, "anchors_omitted": 0, "candidates": candidates}
    else:
        kept, sel = _select(entries, links, cap)
    kept_seqs = {e["seq"] for e in kept}
    omitted = [e for e in entries if e["seq"] not in kept_seqs]
    shown_links = sorted((ln for ln in links if ln["from_seq"] in kept_seqs and ln["to_seq"] in kept_seqs),
                         key=lambda ln: (ln["kind"], ln["from_seq"], ln["to_seq"]))
    # références existantes dont l'autre extrémité n'est pas dans la sélection : jamais présentées comme entièrement visibles
    reply_target = {ln["from_seq"]: ln["to_seq"] for ln in links if ln["kind"] == "reply"}
    for e in kept:
        f = e["fields"]
        lr = f.get("linked_replies")
        replies_all = replies.get(e["refs"]["msg_id"] or "", []) if e["kind"] == "BOARD" else []
        e["omitted_refs"] = {
            "in_reply_to": e["seq"] in reply_target and reply_target[e["seq"]] not in kept_seqs,
            "linked_replies": sum(1 for r in replies_all if r not in kept_seqs) if lr is not None else 0,
            "corrected_by": sum(1 for c in corr_all.get(e["seq"], []) if c not in kept_seqs),
            "corrects": bool(e["kind"] == "CORRECTION" and f.get("target_projected") and f.get("corrects_seq") not in kept_seqs)}
        if e["kind"] == "CORRECTION":
            f["target_shown"] = bool(f.get("target_projected") and f.get("corrects_seq") in kept_seqs)
    by_kind: dict[str, int] = {}
    for e in kept:
        by_kind[e["kind"]] = by_kind.get(e["kind"], 0) + 1
    om_kind: dict[str, int] = {}
    om_seat: dict[str, int] = {}
    om_inject: dict[str, int] = {}
    for e in omitted:
        om_kind[e["kind"]] = om_kind.get(e["kind"], 0) + 1
        om_seat[e["seat"] or ""] = om_seat.get(e["seat"] or "", 0) + 1
        om_inject[e["inject_ref"] or ""] = om_inject.get(e["inject_ref"] or "", 0) + 1
    ranges: list[dict[str, int]] = []                  # plages CONSÉCUTIVES d'entrées omises (dans l'ordre des entrées)
    run: list[int] = []
    for e in entries:
        if e["seq"] in kept_seqs:
            if run:
                ranges.append({"from_seq": run[0], "to_seq": run[-1], "count": len(run)})
                run = []
        else:
            run.append(e["seq"])
    if run:
        ranges.append({"from_seq": run[0], "to_seq": run[-1], "count": len(run)})

    def top(d: dict[str, int]) -> dict[str, int]:     # les groupes les plus touchés d'abord, à égalité par clé ; borné, total fourni à part
        return {k: d[k] for k in sorted(d, key=lambda x: (-d[x], x))[:MAX_RANGES]}

    truncation = {"truncated": bool(omitted), "kept": len(kept), "omitted": len(omitted),
                  "first_kept_seq": kept[0]["seq"] if kept else None, "last_kept_seq": kept[-1]["seq"] if kept else None,
                  "omitted_from_seq": omitted[0]["seq"] if omitted else None,
                  "omitted_by_kind": {k: om_kind[k] for k in sorted(om_kind)},
                  "policy": POLICY_BALANCED if omitted else POLICY_ALL, "cap": cap, "selected_by_rule": sel["selected_by_rule"],
                  "anchors_omitted": sel["anchors_omitted"] if omitted else 0,
                  "omitted_by_seat": top(om_seat), "omitted_by_seat_total": len(om_seat),
                  "omitted_by_inject": top(om_inject), "omitted_by_inject_total": len(om_inject),
                  "omitted_ranges": ranges[:MAX_RANGES], "omitted_ranges_total": len(ranges)}
    counts = {"candidates": candidates, "kept": len(kept), "omitted": len(omitted),
              "entries_by_kind": {k: by_kind[k] for k in sorted(by_kind)}, "links": len(shown_links),
              "links_omitted": len(links) - len(shown_links), "corrections_target_not_projected": not_projected,
              "beyond_bound": beyond, "invalid_events": invalid, "unlinked_citation_checks": unlinked_checks}
    return _skeleton(status=status, reason=reason, effective_to_seq=upto, entries=kept, links=shown_links,
                     truncation=truncation, counts=counts, **common)
