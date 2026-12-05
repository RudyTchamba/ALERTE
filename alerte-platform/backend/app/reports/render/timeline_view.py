"""Vue de rendu de la chronologie des décisions (annexe A5) : fonction PURE, partagée par le Markdown et le HTML/PDF.

Le contenu structuré (`decision_timeline`, produit par `audit.timeline`) ne porte que des valeurs indépendantes de la langue.
Ici : traduction des libellés (en/fr, selon `content["language"]` ; seul `en` est produit aujourd'hui par `assemble`) et mise à plat
en lignes. Chaque valeur issue du ledger est marquée `dynamic=True` : le renderer DOIT l'échapper (code inline en Markdown,
autoéchappement Jinja en HTML). Les libellés statiques (`dynamic=False`) viennent de ce module et sont sûrs.

Une version de rapport sans `decision_timeline` (ancien schéma) donne `None` : le renderer n'ajoute alors RIEN (sortie identique)."""
from __future__ import annotations

from typing import Any

from ...audit.timeline import ENTRY_KINDS

LANGS = ("en", "fr")

L: dict[str, dict[str, Any]] = {
    "en": {
        "title": "A5. Decision timeline",
        "intro": "Who recorded what, when, and on which recorded basis. Derived by a deterministic projection of the ledger "
                 "(never edited by hand); it is a restitution of recorded events, not a finding, a legal opinion or a "
                 "conclusion about an institution.",
        "bound": "Read bound: ledger seq <= {bound} (head hash {hash}); timeline version {version}.",
        "status": {"available": "Timeline available.", "unavailable": "TIMELINE UNAVAILABLE: it is not presented as complete.",
                   "unverified": "TIMELINE NOT VERIFIABLE: ledger verification failed or is missing; no entry is shown.",
                   "unverified_partial": "TIMELINE PARTIAL: only the verified part of the ledger is shown.",
                   "inconsistent": "TIMELINE INCONSISTENT: the ledger data is contradictory; no entry is shown."},
        "reason": {"no_ledger_head": "no ledger head available", "invalid_bound": "invalid read bound",
                   "verification_missing": "no ledger verification result", "verification_incomplete": "verified head unknown", "verification_failed": "ledger verification failed",
                   "anchor_or_signature_failure": "anchor or signature check failed", "beyond_verified_head": "events beyond the verified head were ignored",
                   "duplicate_seq": "duplicate sequence numbers", "no_event_source": "no event source", "source_changed": "ledger changed during the read", "source_read_failed": "ledger read failed", "projection_error": "internal projection error"},
        "reason_unknown": "unspecified reason",
        "no_ai": "NO AI: scripted exercise. Entries are not evidence of reasoning or of real interaction between AI agents.",
        "replay": "REPLAY: recorded model outputs replayed.",
        "citations": "Citation verdicts are those recorded at the time by the citation checker; the checker version is not "
                     "determined. They are not a legal validation.",
        "free_text": "Free texts (action, titles, article references) were written by agents, humans or scenario authors: untrusted content, "
                     "not a qualification validated by ALERTE.",
        "truncated": "TRUNCATED: showing {kept} of {total} entries (seq {first}-{last}); {omitted} entries from seq {from_seq} omitted. "
                     "This is not the complete timeline.",
        "links_omitted": "{n} link(s) with an omitted end are not shown.",
        "sampled": "SAMPLED, NOT COMPLETE: {kept} of {total} entries shown (policy {policy}, cap {cap}); {omitted} omitted (by kind: {kinds}; "
                   "{runs} omitted run(s) of consecutive entries). Corrections, errors, state/seat/inject changes, the first and last decision "
                   "of each seat and flagged items (fallback, unverified, objection, refusal, controller conflict) are kept first; the first and the last entry of the exercise are always shown, and the rest is shared between decisions (spread by seat and inject), board messages and human tasks (spread by position), then filled evenly. Absence of an entry is not proof that nothing happened.",
        "anchors_omitted": "{n} significant entries could not be kept within the cap.",
        "ref_notes": {"in_reply_to": "the request this message replies to is not in this selection",
                      "linked_replies": "{n} recorded reply(ies) are not in this selection",
                      "corrected_by": "{n} later correction(s) of this entry are not in this selection",
                      "corrects": "the entry this correction targets is not in this selection"},
        "counts_notice": {"invalid_events": "{n} malformed ledger event(s) were ignored.",
                          "beyond_bound": "{n} event(s) after the read bound were ignored.",
                          "corrections_target_not_projected": "{n} correction(s) target an event not shown in this timeline.",
                          "unlinked_citation_checks": "{n} citation check(s) could not be attached to a decision."},
        "ai_unknown": "AI MODE UNDETERMINED: nothing here establishes whether agents were real.",
        "withheld": "Public report: the free texts of the ledger (titles, actions, article references) are withheld.",
        "text_cut": "(text truncated; original length {n} characters)",
        "text_empty": "(text not displayable; original length {n} characters)",
        "unrecorded_title": "Facts the ledger does not record (absence of an entry is not proof that nothing happened):",
        "unrecorded": {"human_step_skip": "a human step skipped at its deadline", "human_task_cancelled": "a human task cancelled by a seat switch",
                       "rejected_command": "a rejected facilitator command", "rejected_human_decision": "a human decision refused by validation",
                       "ask_legal_answer_checks": "citation checks of legal-adviser answers (not shown here)"},
        "empty": "No entry.",
        "kind": {"INJECT": "Inject", "BOARD": "Board message", "DECISION": "Decision", "SEAT": "Seat change", "HUMAN": "Human task",
                 "ERROR": "Recorded error", "STATE": "Exercise state", "CORRECTION": "Correction", "FACILITATOR": "Facilitator command"},
        "controller": {"agent": "agent", "human": "human", "scripted": "scripted", "unknown": "unknown"},
        "basis": {"act_author": "from the decision author", "act_actor": "from the recorded actor class", "act_kind": "from the event type",
                  "snapshot": "from the exercise snapshot", "seat_event": "from a seat-change event",
                  "deadline_takeover": "agent takeover after a human deadline", "unknown": "no source"},
        "f": {"time": "time", "sim": "scenario time", "inject": "inject", "round": "round", "seat": "seat", "controller": "controller",
              "seat_controller": "seat controller", "provider": "provider", "conflict": "controller evidence conflicts with the seat state",
              "recipients": "recipients", "tags": "tags", "fault": "fault mode", "title": "title (untrusted)", "to": "to", "type": "type",
              "reply_status": "reply status", "reply_to": "in reply to", "resolved": "reference resolved", "unresolved": "reference NOT resolved in the ledger",
              "linked": "linked replies (seq)", "none_linked": "no linked reply recorded (not a refusal)", "status": "status", "author": "author",
              "outcome": "outcome", "action_code": "action code", "not_recorded": "not recorded", "confidence": "confidence",
              "rationale": "justification recorded (text not reproduced)", "action": "action text (untrusted)", "basis": "legal basis",
              "check": "recorded verdict", "checks": "citation checks (seq: passed/total)", "changed": "controller change", "from": "from",
              "reason_code": "reason", "task": "task", "fallback": "fallback", "component": "component", "next": "next action",
              "command": "command", "budget": "extra budget", "corrects": "corrects seq", "has_repl": "replacement recorded",
              "corrected_by": "corrected later by seq", "more": "(+{n} more)", "yes": "yes", "no": "no"},
        "notes": {"fallback": "fallback decision: substituted by the runtime, not an institutional decision",
                  "not_recorded": "no decision was recorded for this activation",
                  "not_verified": "citation verification did not succeed for this decision",
                  "takeover": "seat controller stays human: the agent played this activation after the human deadline expired",
                  "no_change": "this event does not change the seat controller"},
    },
    "fr": {
        "title": "A5. Chronologie des décisions",
        "intro": "Qui a enregistré quoi, quand, et sur quelle base enregistrée. Dérivée du ledger par une projection déterministe "
                 "(jamais éditée à la main) ; c'est une restitution d'événements enregistrés, pas un constat, un avis juridique ni "
                 "une conclusion sur une institution.",
        "bound": "Borne de lecture : seq du ledger <= {bound} (empreinte de tête {hash}) ; version de la chronologie {version}.",
        "status": {"available": "Chronologie disponible.", "unavailable": "CHRONOLOGIE INDISPONIBLE : elle n'est pas présentée comme complète.",
                   "unverified": "CHRONOLOGIE NON VÉRIFIABLE : la vérification du ledger a échoué ou manque ; aucune entrée affichée.",
                   "unverified_partial": "CHRONOLOGIE PARTIELLE : seule la partie vérifiée du ledger est affichée.",
                   "inconsistent": "CHRONOLOGIE INCOHÉRENTE : les données du ledger se contredisent ; aucune entrée affichée."},
        "reason": {"no_ledger_head": "aucune tête de ledger disponible", "invalid_bound": "borne de lecture invalide",
                   "verification_missing": "aucun résultat de vérification du ledger", "verification_incomplete": "tête vérifiée inconnue", "verification_failed": "vérification du ledger échouée",
                   "anchor_or_signature_failure": "contrôle d'ancre ou de signature échoué", "beyond_verified_head": "événements au-delà de la tête vérifiée ignorés",
                   "duplicate_seq": "numéros de séquence dupliqués", "no_event_source": "aucune source d'événements", "source_changed": "le ledger a changé pendant la lecture", "source_read_failed": "lecture du ledger impossible", "projection_error": "erreur interne de projection"},
        "reason_unknown": "motif non précisé",
        "no_ai": "SANS IA : exercice scripté. Les entrées ne prouvent ni un raisonnement ni une interaction réelle entre agents IA.",
        "replay": "REJEU : sorties de modèle enregistrées rejouées.",
        "citations": "Les verdicts de citation sont ceux enregistrés à l'époque par le contrôleur de citations ; la version du contrôleur "
                     "n'est pas déterminée. Ils ne valent pas validation juridique.",
        "free_text": "Les textes libres (action, titres, références d'article) ont été écrits par des agents, des humains ou des auteurs de scénario : "
                     "contenu non fiable, pas une qualification validée par ALERTE.",
        "truncated": "TRONQUÉE : {kept} entrées affichées sur {total} (seq {first}-{last}) ; {omitted} entrées à partir de la seq {from_seq} omises. "
                     "Ce n'est pas la chronologie complète.",
        "links_omitted": "{n} lien(s) dont une extrémité est omise ne sont pas affichés.",
        "sampled": "ÉCHANTILLONNÉE, NON COMPLÈTE : {kept} entrées affichées sur {total} (politique {policy}, plafond {cap}) ; {omitted} omises "
                   "(par type : {kinds} ; {runs} plage(s) d'entrées consécutives omises). Les corrections, erreurs, changements d'état, de siège "
                   "et d'inject, la première et la dernière décision de chaque siège et les éléments signalés (repli, non vérifié, objection, refus, "
                   "conflit de contrôleur) sont conservés en priorité ; la première et la dernière entrée de l'exercice sont toujours montrées, le reste est partagé entre décisions (réparties par siège et par inject), messages du tableau et tâches humaines (réparties par position), puis complété régulièrement. L'absence d'une entrée ne prouve pas qu'il ne s'est rien passé.",
        "anchors_omitted": "{n} entrées significatives n'ont pas pu être conservées dans le plafond.",
        "ref_notes": {"in_reply_to": "la demande à laquelle ce message répond n'est pas dans cette sélection",
                      "linked_replies": "{n} réponse(s) enregistrée(s) ne sont pas dans cette sélection",
                      "corrected_by": "{n} correction(s) ultérieure(s) de cette entrée ne sont pas dans cette sélection",
                      "corrects": "l'entrée visée par cette correction n'est pas dans cette sélection"},
        "counts_notice": {"invalid_events": "{n} événement(s) du ledger mal formé(s) ignoré(s).",
                          "beyond_bound": "{n} événement(s) au-delà de la borne de lecture ignoré(s).",
                          "corrections_target_not_projected": "{n} correction(s) visent un événement absent de cette chronologie.",
                          "unlinked_citation_checks": "{n} contrôle(s) de citation non rattaché(s) à une décision."},
        "ai_unknown": "MODE IA INDÉTERMINÉ : rien ici n'établit que les agents étaient réels.",
        "withheld": "Rapport public : les textes libres du ledger (titres, actions, références d'article) sont retenus.",
        "text_cut": "(texte tronqué ; longueur d'origine {n} caractères)",
        "text_empty": "(texte non affichable ; longueur d'origine {n} caractères)",
        "unrecorded_title": "Faits que le ledger n'enregistre pas (l'absence d'entrée ne prouve pas qu'il ne s'est rien passé) :",
        "unrecorded": {"human_step_skip": "une étape humaine ignorée à l'échéance", "human_task_cancelled": "une tâche humaine annulée par un changement de siège",
                       "rejected_command": "une commande d'animateur rejetée", "rejected_human_decision": "une décision humaine refusée par la validation",
                       "ask_legal_answer_checks": "les contrôles de citations des réponses du conseiller juridique (non affichés ici)"},
        "empty": "Aucune entrée.",
        "kind": {"INJECT": "Inject", "BOARD": "Message du tableau", "DECISION": "Décision", "SEAT": "Changement de siège", "HUMAN": "Tâche humaine",
                 "ERROR": "Erreur enregistrée", "STATE": "État de l'exercice", "CORRECTION": "Correction", "FACILITATOR": "Commande de l'animateur"},
        "controller": {"agent": "agent", "human": "humain", "scripted": "scripté", "unknown": "inconnu"},
        "basis": {"act_author": "d'après l'auteur de la décision", "act_actor": "d'après la classe d'acteur enregistrée", "act_kind": "d'après le type d'événement",
                  "snapshot": "d'après le snapshot de l'exercice", "seat_event": "d'après un changement de siège", "deadline_takeover": "reprise par l'agent après l'échéance humaine",
                  "unknown": "aucune source"},
        "f": {"time": "heure", "sim": "heure du scénario", "inject": "inject", "round": "tour", "seat": "siège", "controller": "contrôleur",
              "seat_controller": "contrôleur du siège", "provider": "fournisseur", "conflict": "l'indice de contrôleur contredit l'état du siège",
              "recipients": "destinataires", "tags": "étiquettes", "fault": "mode de panne", "title": "titre (non fiable)", "to": "à", "type": "type",
              "reply_status": "statut de réponse", "reply_to": "en réponse à", "resolved": "référence résolue", "unresolved": "référence NON résolue dans le ledger",
              "linked": "réponses liées (seq)", "none_linked": "aucune réponse liée enregistrée (ce n'est pas un refus)", "status": "statut", "author": "auteur",
              "outcome": "issue", "action_code": "code d'action", "not_recorded": "non enregistré", "confidence": "confiance",
              "rationale": "justification enregistrée (texte non reproduit)", "action": "texte de l'action (non fiable)", "basis": "base légale",
              "check": "verdict enregistré", "checks": "contrôles de citations (seq : réussis/total)", "changed": "changement de contrôleur", "from": "de",
              "reason_code": "motif", "task": "tâche", "fallback": "repli", "component": "composant", "next": "action suivante",
              "command": "commande", "budget": "budget supplémentaire", "corrects": "corrige la seq", "has_repl": "remplacement enregistré",
              "corrected_by": "corrigé plus tard par la seq", "more": "(+{n} de plus)", "yes": "oui", "no": "non"},
        "notes": {"fallback": "décision de repli : substituée par le runtime, pas une décision institutionnelle",
                  "not_recorded": "aucune décision n'a été enregistrée pour cette activation",
                  "not_verified": "la vérification des citations n'a pas réussi pour cette décision",
                  "takeover": "le contrôleur du siège reste humain : l'agent a joué cette activation après l'échéance humaine",
                  "no_change": "cet événement ne change pas le contrôleur du siège"},
    },
}


def _n(x: Any) -> Any:
    """Entier du DTO inséré dans un libellé statique : tout autre type est neutralisé (contenu altéré)."""
    return x if type(x) is int else "?"  # noqa: E721 - exclut bool


def _d(x: Any) -> dict[str, Any]:
    return x if isinstance(x, dict) else {}


def _lang(lang: Any) -> str:
    return lang if isinstance(lang, str) and lang in LANGS else "en"


def _v(value: Any) -> dict[str, Any]:
    """Valeur DYNAMIQUE (issue du ledger) : à échapper par le renderer."""
    return {"text": "" if value is None else str(value), "dynamic": True}


def _s(value: str) -> dict[str, Any]:
    """Libellé STATIQUE (de ce module) : sûr."""
    return {"text": value, "dynamic": False}


def _tok(table: dict[str, str], value: Any) -> dict[str, Any]:
    """Jeton énuméré : traduit si connu (statique), sinon valeur brute dynamique."""
    return _s(table[value]) if isinstance(value, str) and value in table else _v(value)


def _item(label: str, *values: dict[str, Any]) -> dict[str, Any]:
    return {"label": label, "vals": list(values)}


def _more(lab: dict[str, Any], shown: int, total: Any) -> list[dict[str, Any]]:
    return [_s(lab["f"]["more"].format(n=total - shown))] if type(total) is int and total > shown else []


def _text_item(label: str, t: Any, lab: dict[str, Any]) -> list[dict[str, Any]]:
    """Texte libre non fiable : jamais effacé ni tronqué en silence (longueur d'origine et marque de coupe toujours montrées)."""
    if not isinstance(t, dict):
        return []
    n = t.get("original_length")
    if t.get("text"):
        return [_item(label, _v(t["text"]), *([_s(lab["text_cut"].format(n=n))] if t.get("truncated") else []))]
    return [_item(label, _s(lab["text_empty"].format(n=n)))] if t.get("truncated") else []


def _entry_rows(e: dict[str, Any], lab: dict[str, Any]) -> dict[str, Any]:
    f, fl, k = _d(e.get("fields")), lab["f"], e.get("kind")
    head = [{"label": "", "vals": [_tok(lab["kind"], k)]}]
    if e.get("real_time"):
        head.append(_item(fl["time"], _v(e["real_time"])))
    if e.get("sim_time"):
        head.append(_item(fl["sim"], _v(e["sim_time"])))
    if e.get("inject_ref"):
        head.append(_item(fl["inject"], _v(e["inject_ref"])))
    if e.get("round") is not None:
        head.append(_item(fl["round"], _v(e["round"])))
    if e.get("seat"):
        head.append(_item(fl["seat"], _v(e["seat"]) if not e.get("institution") else _v(f"{e['seat']} ({e['institution']})")))
    d: list[dict[str, Any]] = []
    notes: list[dict[str, Any]] = []
    if e.get("controller_at_act"):
        d.append(_item(fl["controller"], _tok(lab["controller"], e["controller_at_act"]),
                       _s("(" + lab["basis"].get(e.get("controller_basis") or "unknown", lab["basis"]["unknown"]) + ")")))
        if e.get("seat_controller") and e.get("seat_controller") != e.get("controller_at_act"):
            d.append(_item(fl["seat_controller"], _tok(lab["controller"], e["seat_controller"])))
        if e.get("provider"):
            d.append(_item(fl["provider"], _v(e["provider"])))
        if e.get("controller_conflict"):
            notes.append(_s(fl["conflict"]))
        if e.get("controller_basis") == "deadline_takeover":
            notes.append(_s(lab["notes"]["takeover"]))
    t = _d(e.get("untrusted_text"))
    if k == "INJECT":
        d += [_item(fl["recipients"], *[_v(x) for x in f.get("recipients") or []], *_more(lab, len(f.get("recipients") or []), f.get("recipients_total"))),
              _item(fl["tags"], *[_v(x) for x in f.get("tags") or []], *_more(lab, len(f.get("tags") or []), f.get("tags_total"))),
              _item(fl["fault"], _v(f.get("fault_mode")))]
        d += _text_item(fl["title"], t.get("title"), lab)
    elif k == "BOARD":
        d += [_item(fl["to"], _v(f.get("to"))), _item(fl["type"], _v(f.get("msg_type")))]
        if f.get("reply_status"):
            d.append(_item(fl["reply_status"], _v(f["reply_status"])))
        if f.get("in_reply_to"):
            d.append(_item(fl["reply_to"], _v(f["in_reply_to"]), _s(fl["resolved"] if f.get("in_reply_to_resolved") else fl["unresolved"])))
        if f.get("msg_type") == "REQUEST":
            lr = f.get("linked_replies") or []
            d.append(_item(fl["linked"], *[_v(x) for x in lr], *_more(lab, len(lr), f.get("linked_replies_total"))) if lr
                     else _item(fl["none_linked"]))
    elif k == "DECISION":
        d += [_item(fl["status"], _v(f.get("status")) if f.get("status") else _s(fl["not_recorded"])),
              _item(fl["author"], _v(f.get("author")) if f.get("author") else _s(fl["not_recorded"])),
              _item(fl["outcome"], _v(f.get("outcome")) if f.get("outcome") else _s(fl["not_recorded"])),
              _item(fl["action_code"], _v(f.get("action_code")) if f.get("action_code") else _s(fl["not_recorded"]))]
        if f.get("confidence"):
            d.append(_item(fl["confidence"], _v(f["confidence"])))
        if f.get("rationale_present"):
            d.append(_item(fl["rationale"], _s(fl["yes"])))
        d += _text_item(fl["action"], t.get("action"), lab)
        for b in f.get("legal_basis") or []:
            d.append(_item(fl["basis"], _v(b.get("chunk_id")), *([_v(b["article"])] if b.get("article") else []),
                           _s(fl["check"] + ":"), _v(b.get("check")), *([_v(b["reason"])] if b.get("reason") else [])))
        d += [_item(fl["basis"], *_more(lab, len(f.get("legal_basis") or []), f.get("legal_basis_total")))] if \
            isinstance(f.get("legal_basis_total"), int) and f["legal_basis_total"] > len(f.get("legal_basis") or []) else []
        if f.get("citation_checks"):
            d.append(_item(fl["checks"], *[_v(f"{c['seq']}: {c['passed']}/{c['total']}") for c in f["citation_checks"]],
                           *_more(lab, len(f["citation_checks"]), f.get("citation_checks_total"))))
        if f.get("author") == "fallback":
            notes.append(_s(lab["notes"]["fallback"]))
        if f.get("status") == "not_recorded":
            notes.append(_s(lab["notes"]["not_recorded"]))
        if f.get("status") == "not_verified":
            notes.append(_s(lab["notes"]["not_verified"]))
    elif k == "SEAT":
        d += [_item(fl["from"], _tok(lab["controller"], f.get("from"))), _item(fl["to"], _tok(lab["controller"], f.get("to")))]
        if f.get("reason_code"):
            d.append(_item(fl["reason_code"], _v(f["reason_code"])))
        if f.get("changes_seat_controller") is False:
            notes.append(_s(lab["notes"]["no_change"]))
    elif k == "HUMAN":
        d += [_item(fl["task"], _v(f.get("task_kind")))] + ([_item(fl["fallback"], _v(f["fallback"]))] if f.get("fallback") else [])
    elif k == "ERROR":
        d += [_item(fl["component"], _v(f.get("component")))] + ([_item(fl["next"], _v(f["next_action"]))] if f.get("next_action") else [])
    elif k == "STATE":
        d += [_item(fl["from"], _v(f.get("from"))), _item(fl["status"], _v(f.get("to")))] + \
             ([_item(fl["reason_code"], _v(f["reason"]))] if f.get("reason") else [])
    elif k == "CORRECTION":
        d += [_item(fl["corrects"], _v(f.get("corrects_seq")))] if f.get("corrects_seq") is not None else []
        d += [_item(fl["has_repl"], _s(fl["yes"] if f.get("has_replacement") else fl["no"]))]
    elif k == "FACILITATOR":
        d += [_item(fl["command"], _v(f.get("command")))] + ([_item(fl["budget"], _v(f["extend_budget"]))] if f.get("extend_budget") is not None else [])
    refs = _d(e.get("omitted_refs"))
    for key in ("in_reply_to", "linked_replies", "corrected_by", "corrects"):
        v = refs.get(key)
        if v is True or (type(v) is int and v > 0):
            notes.append(_s(lab["ref_notes"][key].format(n=_n(v)) if key in ("linked_replies", "corrected_by") else lab["ref_notes"][key]))
    if e.get("corrected_by"):
        d.append(_item(fl["corrected_by"], *[_v(x) for x in e["corrected_by"]], *_more(lab, len(e["corrected_by"]), e.get("corrected_by_total"))))
    return {"seq": _n(e.get("seq")), "head": head, "details": d, "notes": notes}


def withhold_free_text(tl: dict[str, Any]) -> dict[str, Any]:
    """Copie de la chronologie SANS textes libres (titres, actions, références d'article) : rapport public. Ne modifie pas l'original."""
    out = dict(tl)
    out["free_text_withheld"] = True
    out["entries"] = [
        {**e, "untrusted_text": {}, "fields": {**_d(e.get("fields")), **(
            {"legal_basis": [{**_d(b), "article": None} for b in _d(e.get("fields")).get("legal_basis") or []]}
            if isinstance(_d(e.get("fields")).get("legal_basis"), list) else {})}} if isinstance(e, dict) else e
        for e in tl.get("entries") or []] if isinstance(tl.get("entries"), list) else tl.get("entries")
    return out


def build_view(tl: Any, lang: Any = "en", withhold: bool = False) -> dict[str, Any] | None:
    """Vue prête à rendre, ou None si le contenu n'a pas de chronologie (ancienne version : aucune section).
    Contenu altéré/illisible : section visible « indisponible » (jamais d'exception de rendu, jamais une section vide « complète »)."""
    if not isinstance(tl, dict):
        return None
    try:
        return _build_view(withhold_free_text(tl) if (withhold or tl.get("free_text_withheld")) else tl, lang)
    except Exception:  # noqa: BLE001 - filet : le rapport reste exportable, l'échec est visible
        lab = L[_lang(lang)]
        return {"lang": _lang(lang), "title": lab["title"], "intro": lab["intro"], "bound": _v(""), "status": "unavailable",
                "notices": [_s(lab["status"]["unavailable"] + " [" + lab["reason"]["projection_error"] + "]")], "rows": [], "empty": lab["empty"],
                "unrecorded_title": lab["unrecorded_title"], "unrecorded": [], "links_count": 0}


def _build_view(tl: dict[str, Any], lang: Any) -> dict[str, Any]:
    lab = L[_lang(lang)]
    status = tl.get("status") if isinstance(tl.get("status"), str) else "unavailable"
    notices: list[dict[str, Any]] = [_s(lab["status"].get(status, lab["status"]["unavailable"]))]
    if tl.get("reason"):
        why = lab["reason"].get(tl["reason"]) if isinstance(tl["reason"], str) else None
        notices[0] = _s(lab["status"].get(status, lab["status"]["unavailable"]) + " [" + (why or lab["reason_unknown"]) + "]")
    ai = tl.get("ai_mode")
    if ai == "scripted":
        notices.append(_s(lab["no_ai"]))
    elif ai == "cassette":
        notices.append(_s(lab["replay"]))
    elif ai != "ai":
        notices.append(_s(lab["ai_unknown"]))
    if tl.get("free_text_withheld"):
        notices.append(_s(lab["withheld"]))
    tr, cnt = _d(tl.get("truncation")), _d(tl.get("counts"))
    if tl.get("truncated") and tr.get("policy") == "balanced-2":
        kinds = ", ".join(f"{k} {_n(v)}" for k, v in sorted(_d(tr.get("omitted_by_kind")).items()) if k in ENTRY_KINDS) or "-"
        notices.append(_s(lab["sampled"].format(kept=_n(tr.get("kept")), total=_n(cnt.get("candidates")), policy="balanced-2", cap=_n(tr.get("cap")),
                                                omitted=_n(tr.get("omitted")), kinds=kinds, runs=_n(tr.get("omitted_ranges_total")))))
        if _n(tr.get("anchors_omitted")) not in (0, "?"):
            notices.append(_s(lab["anchors_omitted"].format(n=_n(tr.get("anchors_omitted")))))
    elif tl.get("truncated"):
        notices.append(_s(lab["truncated"].format(kept=_n(tr.get("kept")), total=_n(cnt.get("candidates")), first=_n(tr.get("first_kept_seq")),
                                                  last=_n(tr.get("last_kept_seq")), omitted=_n(tr.get("omitted")), from_seq=_n(tr.get("omitted_from_seq")))))
    if cnt.get("links_omitted"):
        notices.append(_s(lab["links_omitted"].format(n=_n(cnt["links_omitted"]))))
    for k, tmpl in lab["counts_notice"].items():
        if isinstance(cnt.get(k), int) and cnt[k] > 0:
            notices.append(_s(tmpl.format(n=_n(cnt[k]))))
    notices += [_s(lab["citations"])] + ([] if tl.get("free_text_withheld") else [_s(lab["free_text"])])
    bound = lab["bound"].format(bound=tl.get("effective_to_seq") if tl.get("effective_to_seq") is not None else "-", hash=(tl.get("head_hash") or "-")[:16], version=tl.get("timeline_version"))
    entries = [e for e in tl.get("entries") or [] if isinstance(e, dict)]
    links = [ln for ln in tl.get("links") or [] if isinstance(ln, dict)]
    return {"lang": _lang(lang), "title": lab["title"], "intro": lab["intro"], "bound": _v(bound), "status": status, "notices": notices,
            "rows": [_entry_rows(e, lab) for e in entries], "empty": lab["empty"] if (not entries and status in ("available", "unverified_partial")) else None,
            "unrecorded_title": lab["unrecorded_title"],
            "unrecorded": [lab["unrecorded"].get(n, "") for n in tl.get("unrecorded_notes") or [] if isinstance(n, str) and n in lab["unrecorded"]],
            "links_count": len(links)}


# --------------------------------------------------------------------------- Markdown
def md_code(value: Any) -> str:
    """Valeur dynamique en code inline Markdown : délimiteur de backticks plus long que toute suite interne, bordé d'espaces ;
    aucun retour à la ligne ni caractère de contrôle ; rien n'y est interprété (HTML, liens, emphase, balises)."""
    text = "" if value is None else str(value)
    text = "".join(" " if (ch in "\r\n\t\x01" or ord(ch) < 32) else ch for ch in text).strip()
    if not text:
        return "—"
    longest = run = 0
    for ch in text:
        run = run + 1 if ch == "`" else 0
        longest = max(longest, run)
    fence = "`" * (longest + 1)
    return f"{fence} {text} {fence}"


def _md_value(v: dict[str, Any]) -> str:
    return md_code(v["text"]) if v["dynamic"] else v["text"]


def render_markdown_section(view: dict[str, Any]) -> list[str]:
    out = ["", f"### {view['title']}", "", view["intro"], "", "- " + _md_value(view["bound"])]
    out += [f"> {n['text']}" for n in view["notices"]]
    if view["empty"]:
        out += ["", view["empty"]]
    for r in view["rows"]:
        head = " · ".join((f"{i['label']}: " if i["label"] else "") + " ".join(_md_value(v) for v in i["vals"]) for i in r["head"])
        out += ["", f"- **#{r['seq']}** · {head}"]   # `seq` : entier garanti par `_n`
        for i in r["details"]:
            vals = " ".join(_md_value(v) for v in i["vals"])
            out.append(f"  - {i['label']}" + (f": {vals}" if vals else ""))
        out += [f"  - _{n['text']}_" for n in r["notes"]]
    if view["unrecorded"]:
        out += ["", view["unrecorded_title"], ""] + [f"- {u}" for u in view["unrecorded"]]
    return out
