"""Chronologie des décisions (audit/timeline.py) : projection PURE sur ledgers SYNTHÉTIQUES.

Statut de ces tests : AUTOMATED_TESTS_PASS sur données fabriquées. Ils prouvent la mécanique de la projection ; ils ne prouvent
PAS que de vrais agents produisent de vraies interactions institutionnelles (validation réelle : NOT TESTED)."""
from __future__ import annotations

import json
import random
from typing import Any

from app.audit import timeline as tl
from app.audit.events import EventType

OK = {"ok": True, "checked": 10_000, "head_seq": 10_000, "first_bad_seq": None, "reason": None}
SNAP = {"institutions": [{"id": "i1", "code": "MET"}, {"id": "i2", "code": "DPC"}],
        "seats": [{"seat_id": "s-met", "code": "MET", "institution_id": "i1", "controller": "agent",
                   "agent": {"model_profile": {"provider": "scripted"}}},
                  {"seat_id": "s-dpc", "code": "DPC", "institution_id": "i2", "controller": "human", "agent": None}]}


def ev(seq: int, type_: str, payload: dict[str, Any] | None = None, *, actor: str = "coord", seat_id: str | None = None,
       real: str | None = None, sim: str | None = None) -> dict[str, Any]:
    return {"seq": seq, "type": type_, "actor": actor, "seat_id": seat_id, "sim_time": sim,
            "real_time": real or f"2026-11-21T08:{seq % 60:02d}:00.000Z", "payload": payload or {}}


def build(events, snap=SNAP, head=None, verification=OK, **kw):
    head = head if head is not None else (max((e["seq"] for e in events), default=0) if events else 0)
    return tl.build_timeline(events, snap, head, verification=verification, head_hash="h" * 64, snapshot_sha256="s" * 64, **kw)


def decision(seq, seat="MET", **kw):
    p = {"decision_id": f"d{seq}", "seat_code": seat, "inject_ref": "inj-1", "round": 1, "action": "act", "action_code": "a1",
         "outcome": "act", "confidence": "high", "rationale": "R", "legal_basis": [], "status": "recorded", "author": "agent"}
    p.update(kw)
    return ev(seq, "DECISION", p, actor=f"seat:{seat}")


def board(seq, frm="MET", to="DPC", mtype="INFO", mid=None, irt=None, status=None, rnd=1, actor=None):
    return ev(seq, "BOARD", {"msg_id": mid or f"m{seq}", "from": frm, "to": to, "msg_type": mtype, "body": "BODY-SECRET",
                             "in_reply_to": irt, "reply_status": status, "inject_ref": "inj-1", "round": rnd},
              actor=actor or f"seat:{frm}")


def inject(seq, ref="inj-1", **kw):
    p = {"inject_ref": ref, "seq": 1, "title": "Crue", "body": "BODY-SECRET", "recipients": ["MET"], "tags": ["flood"],
         "fault_mode": "none", "surprise": False}
    p.update(kw)
    return ev(seq, "INJECT", p, actor="coord")


def by_seq(t, seq):
    return next(e for e in t["entries"] if e["seq"] == seq)


# =========================================================================== 16.1 projection
def test_empty_valid_ledger_is_available_and_empty():
    t = tl.build_timeline([], SNAP, None, verification={"ok": True, "checked": 0, "head_seq": None})  # head_seq None (verify réel)
    assert t["status"] == "available" and t["as_of_seq"] == 0 and t["entries"] == [] and not t["truncated"]
    t2 = build([])
    assert t2["status"] == "available" and t2["entries"] == []


def test_no_events_source_or_no_head_is_unavailable_never_empty():
    assert tl.build_timeline(None, SNAP, 5, verification=OK)["status"] == "unavailable"
    t = tl.build_timeline([ev(1, "STATE")], SNAP, None, verification=OK)  # tête inconnue alors que le ledger n'est pas vide
    assert t["status"] == "unavailable" and t["entries"] == []


def test_single_and_multiple_injects_rounds_institutions_in_ledger_order():
    events = [inject(1), board(2, "MET", "DPC", rnd=1), decision(3, "MET"), board(4, "DPC", "MET", rnd=2, actor="human:Alice"),
              inject(5, "inj-2"), decision(6, "DPC", round=2, inject_ref="inj-2", author="human")]
    t = build(events)
    assert [e["seq"] for e in t["entries"]] == [1, 2, 3, 4, 5, 6]
    assert [e["kind"] for e in t["entries"]] == ["INJECT", "BOARD", "DECISION", "BOARD", "INJECT", "DECISION"]
    assert {e["institution"] for e in t["entries"] if e["seat"]} == {"MET", "DPC"}
    assert by_seq(t, 4)["round"] == 2 and by_seq(t, 6)["inject_ref"] == "inj-2"
    assert t["counts"]["entries_by_kind"] == {"BOARD": 2, "DECISION": 2, "INJECT": 2}


def test_order_follows_seq_not_identifiers_or_input_order():
    events = [decision(9, "MET", decision_id="aaa"), decision(2, "MET", decision_id="zzz"), decision(5, "MET", decision_id="mmm")]
    t = build(events, head=9)
    assert [e["refs"]["decision_id"] for e in t["entries"]] == ["zzz", "mmm", "aaa"]


def test_permutation_of_input_gives_identical_output():
    events = [inject(1), board(2, mtype="REQUEST", mid="r1"), board(3, "DPC", "MET", irt="r1", status="accepted", actor="human:X"),
              decision(4), ev(5, "STATE", {"from": "running", "to": "completed", "reason": "all_injects_closed"}, actor="system")]
    ref = json.dumps(build(events), sort_keys=False)
    rnd = random.Random(7)
    for _ in range(10):
        shuffled = list(events)
        rnd.shuffle(shuffled)
        assert json.dumps(build(shuffled), sort_keys=False) == ref  # y compris l'ORDRE des clés


def test_two_identical_calls_are_byte_equal_and_hostile_content_stays_json_serializable():
    hostile = [decision(1, action="x" * 10 ** 6, round=10 ** 5000), inject(2, recipients=["r" * 5000] * 300, title="\ud800\x01‮"),
               ev(3, "FACILITATOR", {"command": "resume", "args": {"extend_budget": 10 ** 5000}})]
    a, b = json.dumps(build(hostile)), json.dumps(build(hostile))
    assert a == b and by_seq(build(hostile), 1)["round"] is None      # entier géant : non conforme, jamais sérialisé


def test_events_beyond_bound_are_ignored_and_counted():
    events = [inject(1), decision(2), decision(3), decision(4)]
    t = tl.build_timeline(events, SNAP, 2, verification=OK)
    assert [e["seq"] for e in t["entries"]] == [1, 2] and t["counts"]["beyond_bound"] == 2 and t["as_of_seq"] == 2
    assert max(e["seq"] for e in t["entries"]) <= t["as_of_seq"]


def test_optional_fields_absent_are_none_not_invented():
    t = build([ev(1, "DECISION", {}), ev(2, "BOARD", {}), ev(3, "INJECT", {}), ev(4, "HUMAN", {}), ev(5, "ERROR", {}),
               ev(6, "STATE", {}), ev(7, "CORRECTION", {}), ev(8, "SEAT", {}), ev(9, "FACILITATOR", {})])
    d = by_seq(t, 1)
    assert d["seat"] is None and d["inject_ref"] is None and d["round"] is None
    assert d["fields"]["status"] is None and d["fields"]["author"] is None and d["fields"]["action_code"] is None
    assert d["fields"]["legal_basis"] == [] and d["untrusted_text"] == {} and d["fields"]["rationale_present"] is False
    assert d["controller_at_act"] == "unknown"   # jamais déduit d'un nom
    assert by_seq(t, 9)["fields"]["command"] == "other"


def test_duplicate_seq_makes_timeline_inconsistent_not_silently_merged():
    t = build([decision(1), decision(1)], head=1)
    assert t["status"] == "inconsistent" and t["entries"] == [] and t["reason"] == "duplicate_seq"


def test_invalid_seq_values_are_skipped_and_counted():
    bad = [dict(decision(1), seq=True), dict(decision(1), seq="3"), dict(decision(1), seq=0), dict(decision(1), seq=None),
           {"type": "DECISION"}, "not-a-dict"]
    t = build([decision(2)] + bad, head=2)
    assert [e["seq"] for e in t["entries"]] == [2] and t["counts"]["invalid_events"] == len(bad)


def test_verification_failure_keeps_only_verified_prefix_with_explicit_status():
    events = [decision(1), decision(2), decision(3), decision(4)]
    t = tl.build_timeline(events, SNAP, 4, verification={"ok": False, "first_bad_seq": 3, "reason": "broken chain"})
    assert t["status"] == "unverified_partial" and [e["seq"] for e in t["entries"]] == [1, 2] and t["effective_to_seq"] == 2
    assert t["verification"] == {"ok": False, "first_bad_seq": 3, "reason": "broken chain"}
    # échec sans indication de position, ou vérification absente : rien n'est présenté comme complet
    for v in ({"ok": False}, None, {}):
        t = tl.build_timeline(events, SNAP, 4, verification=v)
        assert t["status"] == "unverified" and t["entries"] == []


def test_anchor_only_failure_uses_prefix_before_first_bad_seq():
    events = [decision(1), decision(2)]
    t = tl.build_timeline(events, SNAP, 2, verification={"ok": False, "first_bad_seq": 3, "reason": "ledger truncated after the last anchor"})
    assert t["status"] == "unverified_partial" and [e["seq"] for e in t["entries"]] == [1, 2]


# =========================================================================== 16.2 contrôleur
def test_controller_from_act_evidence_and_snapshot_basis():
    t = build([decision(1, "MET", author="agent"), decision(2, "DPC", author="human"),
               board(3, "MET", "DPC"), board(4, "DPC", "MET", actor="human:Alice")])
    assert (by_seq(t, 1)["controller_at_act"], by_seq(t, 1)["controller_basis"]) == ("agent", "act_author")
    assert (by_seq(t, 2)["controller_at_act"], by_seq(t, 2)["controller_basis"]) == ("human", "act_author")
    assert (by_seq(t, 3)["controller_at_act"], by_seq(t, 3)["controller_basis"]) == ("agent", "act_actor")
    assert (by_seq(t, 4)["controller_at_act"], by_seq(t, 4)["controller_basis"]) == ("human", "act_actor")
    assert by_seq(t, 1)["seat_controller"] == "agent" and by_seq(t, 2)["seat_controller"] == "human"
    assert by_seq(t, 1)["provider"] == "scripted" and by_seq(t, 2)["provider"] is None


def test_seat_state_is_used_when_the_act_carries_no_evidence():
    t = build([ev(1, "DECISION", {"seat_code": "DPC"}), ev(2, "DECISION", {"seat_code": "MET"})])
    assert (by_seq(t, 1)["controller_at_act"], by_seq(t, 1)["controller_basis"]) == ("human", "snapshot")
    assert (by_seq(t, 2)["controller_at_act"], by_seq(t, 2)["controller_basis"]) == ("agent", "snapshot")


def test_scripted_seat_controller_is_kept_raw_not_rewritten():
    snap = {"institutions": [{"id": "i1", "code": "MET"}], "seats": [{"seat_id": "x", "code": "MET", "institution_id": "i1", "controller": "scripted"}]}
    t = build([ev(1, "DECISION", {"seat_code": "MET"})], snap=snap)
    assert by_seq(t, 1)["controller_at_act"] == "scripted" and by_seq(t, 1)["controller_basis"] == "snapshot"


def test_controller_at_the_time_of_the_act_not_at_the_end():
    def sw(seq, frm, to):
        return ev(seq, "SEAT", {"seat": "MET", "from": frm, "to": to, "human_name": "NAME-SECRET", "reason": "seat_switch"},
                  actor="facilitator", seat_id="s-met")

    events = [ev(1, "DECISION", {"seat_code": "MET"}), sw(2, "agent", "human"), ev(3, "DECISION", {"seat_code": "MET"}),
              sw(4, "human", "agent"), ev(5, "DECISION", {"seat_code": "MET"}), sw(6, "agent", "scripted"),
              ev(7, "DECISION", {"seat_code": "MET"})]
    t = build(events)
    assert [by_seq(t, s)["controller_at_act"] for s in (1, 3, 5, 7)] == ["agent", "human", "agent", "scripted"]
    assert all(by_seq(t, s)["controller_basis"] in ("snapshot", "seat_event") for s in (1, 3, 5, 7))
    assert "NAME-SECRET" not in json.dumps(t)


def test_deadline_expired_seat_event_does_not_change_the_seat_controller():
    """Le moteur écrit SEAT(human->agent, deadline_expired) mais ne modifie PAS Seat.controller (reprise = activation seule)."""
    events = [ev(1, "SEAT", {"seat": "DPC", "from": "human", "to": "agent", "reason": "deadline_expired"}, actor="coord", seat_id="s-dpc"),
              ev(2, "DECISION", {"seat_code": "DPC", "author": "human", "status": "recorded"}, actor="human:Alice")]
    t = build(events)
    assert by_seq(t, 1)["fields"]["changes_seat_controller"] is False and by_seq(t, 1)["fields"]["reason_code"] == "deadline_expired"
    assert by_seq(t, 2)["seat_controller"] == "human" and by_seq(t, 2)["controller_at_act"] == "human"
    assert by_seq(t, 2)["controller_conflict"] is False


def test_conflict_between_act_evidence_and_seat_state_is_flagged_not_hidden():
    t = build([ev(1, "DECISION", {"seat_code": "MET", "author": "human"}, actor="human:Alice")])
    e = by_seq(t, 1)
    assert e["controller_at_act"] == "human" and e["seat_controller"] == "agent" and e["controller_conflict"] is True


def test_unknown_seat_missing_snapshot_and_ambiguous_assignment():
    t = build([ev(1, "DECISION", {"seat_code": "ZZZ"}), ev(2, "DECISION", {"seat_code": "MET"})], snap=None)
    assert by_seq(t, 1)["controller_at_act"] == "unknown" and by_seq(t, 2)["controller_at_act"] == "unknown"
    assert t["seats"] == []
    # affectation invalide dans le snapshot -> inconnu (jamais déduit du nom de l'institution)
    snap = {"institutions": [{"id": "i1", "code": "HUMAN-ORG"}], "seats": [{"seat_id": "x", "code": "MET", "institution_id": "i1", "controller": "robot"}]}
    assert by_seq(build([ev(1, "DECISION", {"seat_code": "MET"})], snap=snap), 1)["controller_at_act"] == "unknown"


def test_first_recorded_switch_gives_the_prior_controller_when_snapshot_is_absent():
    events = [ev(1, "DECISION", {"seat_code": "MET"}),
              ev(2, "SEAT", {"seat": "MET", "from": "human", "to": "agent", "reason": "seat_switch"}, actor="facilitator", seat_id="s-met")]
    t = build(events, snap=None)
    assert by_seq(t, 1)["controller_at_act"] == "human" and by_seq(t, 1)["controller_basis"] == "seat_event"


def test_human_submission_is_human_and_task_events_have_no_controller_claim():
    events = [ev(1, "HUMAN", {"task_id": "t", "kind": "task_opened", "by": "coord", "inject_ref": "inj-1", "round": 1,
                              "fallback": "agent_takeover", "seat": "DPC"}, actor="coord", seat_id="s-dpc"),
              ev(2, "HUMAN", {"task_id": "t", "kind": "submitted", "by": "human:NAME-SECRET"}, actor="human:NAME-SECRET", seat_id="s-dpc"),
              ev(3, "HUMAN", {"task_id": "t2", "kind": "expired", "by": "coord", "fallback": "skip", "seat": "DPC"}, actor="coord", seat_id="s-dpc")]
    t = build(events)
    assert by_seq(t, 1)["controller_at_act"] is None and by_seq(t, 3)["controller_at_act"] is None   # acte de `coord`, pas du siège
    assert by_seq(t, 1)["fields"] == {"task_kind": "task_opened", "fallback": "agent_takeover"} and by_seq(t, 1)["round"] == 1
    assert by_seq(t, 2)["controller_at_act"] == "human" and by_seq(t, 2)["seat"] == "DPC"  # siège retrouvé par seat_id
    assert by_seq(t, 3)["fields"] == {"task_kind": "expired", "fallback": "skip"}
    assert "NAME-SECRET" not in json.dumps(t)


# =========================================================================== 16.3 relations
def test_request_without_reply_shows_no_linked_reply_and_creates_no_link():
    t = build([board(1, mtype="REQUEST", mid="r1")])
    assert by_seq(t, 1)["fields"]["linked_replies"] == [] and t["links"] == []


def test_reply_linked_by_in_reply_to_with_status_and_multiple_replies():
    events = [board(1, "MET", "DPC", "REQUEST", "r1"), board(2, "DPC", "MET", "INFO", "a", irt="r1", status="accepted", actor="human:Z"),
              board(3, "DPC", "MET", "INFO", "b", irt="r1", status="refused", actor="human:Z")]
    t = build(events)
    assert by_seq(t, 1)["fields"]["linked_replies"] == [2, 3]
    assert t["links"] == [{"kind": "reply", "from_seq": 2, "to_seq": 1, "reply_status": "accepted", "target_msg_type": "REQUEST",
                           "replier_is_addressee": True},
                          {"kind": "reply", "from_seq": 3, "to_seq": 1, "reply_status": "refused", "target_msg_type": "REQUEST",
                           "replier_is_addressee": True}]
    assert by_seq(t, 2)["fields"]["in_reply_to_resolved"] is True


def test_message_without_in_reply_to_is_never_paired_with_the_latest_request():
    t = build([board(1, "MET", "DPC", "REQUEST", "r1"), board(2, "DPC", "MET", "INFO", "x", actor="human:Z")])
    assert by_seq(t, 1)["fields"]["linked_replies"] == [] and t["links"] == []
    assert by_seq(t, 2)["fields"]["in_reply_to"] is None and by_seq(t, 2)["fields"]["in_reply_to_resolved"] is None


def test_unknown_or_forward_reference_is_unresolved_and_creates_no_link():
    t = build([board(1, "DPC", "MET", "INFO", "a", irt="ghost"), board(2, "DPC", "MET", "INFO", "b", irt="r9"),
               board(3, "MET", "DPC", "REQUEST", "r9")])
    assert by_seq(t, 1)["fields"]["in_reply_to_resolved"] is False and by_seq(t, 2)["fields"]["in_reply_to_resolved"] is False
    assert t["links"] == [] and by_seq(t, 3)["fields"]["linked_replies"] == []


def test_reply_to_a_non_request_message_is_kept_as_a_bare_link_with_target_type():
    t = build([board(1, "MET", "DPC", "INFO", "i1"), board(2, "DPC", "MET", "INFO", "a", irt="i1", actor="human:Z")])
    assert t["links"] == [{"kind": "reply", "from_seq": 2, "to_seq": 1, "reply_status": None, "target_msg_type": "INFO",
                          "replier_is_addressee": True}]
    assert by_seq(t, 1)["fields"]["linked_replies"] is None   # ce n'est pas une demande


def test_decision_is_never_linked_to_a_board_message():
    """Aucune référence enregistrée ne relie une DECISION à un message BOARD (même de type DECISION)."""
    t = build([board(1, "MET", "DPC", "DECISION", "m1"), decision(2, "MET")])
    assert t["links"] == [] and all("msg_id" not in e["fields"] for e in t["entries"])
    assert by_seq(t, 2)["refs"]["msg_id"] is None


def test_reply_after_controller_change_keeps_each_act_controller():
    events = [board(1, "DPC", "MET", "REQUEST", "r1", actor="human:Z"),
              ev(2, "SEAT", {"seat": "MET", "from": "agent", "to": "human", "reason": "seat_switch"}, actor="facilitator", seat_id="s-met"),
              board(3, "MET", "DPC", "INFO", "a", irt="r1", status="accepted", actor="human:Y")]
    t = build(events)
    assert by_seq(t, 3)["controller_at_act"] == "human" and by_seq(t, 3)["seat_controller"] == "human"
    assert t["links"][0]["from_seq"] == 3


# =========================================================================== 16.4 décisions et citations
def test_decision_fields_action_code_present_and_absent():
    t = build([decision(1, action_code="inform_public"), decision(2, action_code=None, action="Alerter la population")])
    assert by_seq(t, 1)["fields"]["action_code"] == "inform_public"
    assert by_seq(t, 2)["fields"]["action_code"] is None                 # jamais fabriqué
    assert by_seq(t, 2)["untrusted_text"]["action"]["text"] == "Alerter la population"
    assert by_seq(build([decision(3, action=None)]), 3)["untrusted_text"] == {}


def test_action_text_is_truncated_at_200_code_points_and_flagged():
    t = build([decision(1, action="é" * 350)])
    a = by_seq(t, 1)["untrusted_text"]["action"]
    assert len(a["text"]) == 200 and a["truncated"] is True and a["original_length"] == 350
    short = by_seq(build([decision(1, action="x" * 200)]), 1)["untrusted_text"]["action"]
    assert short["truncated"] is False and len(short["text"]) == 200


def test_citation_verdicts_are_preserved_as_recorded_values():
    basis = [{"chunk_id": "c1", "article": "Art. 1", "quote": "QUOTE-SECRET", "check": "pass", "reason": "ok"},
             {"chunk_id": "c2", "article": "Art. 2", "quote": "QUOTE-SECRET", "check": "fail", "reason": "quote_not_in_chunk"},
             {"chunk_id": "c3", "article": None, "check": "fail", "reason": "retrieved_not_presented"}]
    t = build([decision(1, legal_basis=basis)])
    lb = by_seq(t, 1)["fields"]["legal_basis"]
    assert [(b["chunk_id"], b["check"], b["reason"]) for b in lb] == [("c1", "pass", "ok"), ("c2", "fail", "quote_not_in_chunk"),
                                                                       ("c3", "fail", "retrieved_not_presented")]
    assert "QUOTE-SECRET" not in json.dumps(t)


def check(seq, did, passes):
    return ev(seq, "CITATION_CHECK", {"decision_id": did, "citations": [{"chunk_id": f"c{i}", "pass": p, "reason": None} for i, p in enumerate(passes)],
                                      "presented": ["PRESENTED-SECRET"]}, actor="seat:MET")


def test_all_citation_checks_are_linked_by_decision_id_before_or_after_the_decision():
    """Chemin réel : relance de citation => DEUX contrôles AVANT la décision ; les fakes de test : un contrôle APRÈS."""
    events = [check(1, "d3", [True, False]), check(2, "d3", [True, True]), decision(3), check(4, "d3", [True])]
    t = build(events)
    assert by_seq(t, 3)["fields"]["citation_checks"] == [{"seq": 1, "total": 2, "passed": 1}, {"seq": 2, "total": 2, "passed": 2},
                                                          {"seq": 4, "total": 1, "passed": 1}]
    assert t["counts"]["entries_by_kind"] == {"DECISION": 1}      # un contrôle n'est pas une entrée
    assert "PRESENTED-SECRET" not in json.dumps(t)


def test_adviser_answer_check_and_orphan_check_are_not_attached():
    events = [ev(1, "CITATION_CHECK", {"answer_id": "a1", "citations": [{"chunk_id": "c", "pass": True}]}), check(2, "ghost", [True]), decision(3)]
    t = build(events)
    assert by_seq(t, 3)["fields"]["citation_checks"] == [] and t["counts"]["unlinked_citation_checks"] == 1


def test_human_decision_fallback_not_recorded_and_not_verified_are_distinguished():
    events = [decision(1, "DPC", author="human"), decision(2, "MET", author="fallback", status="recorded", outcome="refer"),
              decision(3, "MET", status="not_recorded", outcome=None, action=None), decision(4, "MET", status="not_verified")]
    t = build(events)
    assert [(e["fields"]["author"], e["fields"]["status"]) for e in t["entries"]] == [
        ("human", "recorded"), ("fallback", "recorded"), ("agent", "not_recorded"), ("agent", "not_verified")]
    assert by_seq(t, 2)["controller_at_act"] == "agent"       # un repli est une substitution du runtime agent, pas une décision humaine
    assert by_seq(t, 3)["fields"]["outcome"] is None


def test_internal_content_never_leaks():
    secrets = ["RATIONALE-SECRET", "OPTION-SECRET", "BODY-SECRET", "PROMPT-SECRET", "MSG-SECRET", "NAME-SECRET", "ARGS-SECRET",
               "REPLACEMENT-SECRET", "REASON-SECRET", "QUOTE-SECRET"]
    events = [inject(1), board(2, mtype="REQUEST"),
              decision(3, rationale="RATIONALE-SECRET", options_considered=["OPTION-SECRET"], gap_flags=[{"text": "MSG-SECRET"}],
                       legal_basis=[{"chunk_id": "c", "quote": "QUOTE-SECRET", "check": "pass"}], author="human"),
              ev(4, "ERROR", {"component": "runner", "message": "MSG-SECRET traceback", "next_action": "stop"}),
              ev(5, "CORRECTION", {"corrects_seq": 3, "reason": "REASON-SECRET", "replacement": {"x": "REPLACEMENT-SECRET"}}),
              ev(6, "FACILITATOR", {"command": "resume", "args": {"extend_budget": 5, "human_name": "NAME-SECRET", "x": "ARGS-SECRET"}}),
              ev(7, "SEAT", {"seat": "MET", "from": "agent", "to": "human", "human_name": "NAME-SECRET", "reason": "REASON-SECRET"}),
              ev(8, "TOOL_CALL", {"tool": "post", "args": "PROMPT-SECRET"}), ev(9, "LLM_CALL", {"request_blob_sha256": "PROMPT-SECRET"}),
              ev(10, "RETRIEVAL", {"query": "PROMPT-SECRET"}), ev(11, "GAP", {"evidence": "PROMPT-SECRET"}),
              dict(decision(12, "DPC", author="human"), actor="human:NAME-SECRET")]
    t = build(events)
    blob = json.dumps(t, ensure_ascii=False)
    for s in secrets:
        assert s not in blob, s
    assert t["counts"]["entries_by_kind"].get("TOOL_CALL") is None
    assert {e["kind"] for e in t["entries"]} <= set(tl.ENTRY_KINDS)
    assert by_seq(t, 7)["fields"]["reason_code"] is None          # motif libre du facilitateur : omis
    assert by_seq(t, 6)["fields"] == {"command": "resume", "extend_budget": 5}


# =========================================================================== 16.5 erreurs et interruptions
def test_error_state_correction_and_facilitator_are_recorded_prudently():
    events = [ev(1, "ERROR", {"component": "agents.runtime", "message": "boom", "next_action": "fallback decide", "seat": "MET"}, actor="system"),
              ev(2, "STATE", {"from": "running", "to": "stopped", "reason": "stopped_by_facilitator"}, actor="system"),
              ev(3, "CORRECTION", {"corrects_seq": 1, "reason": "r", "replacement": None}),
              ev(4, "CORRECTION", {"corrects_seq": "1", "reason": "r"}), ev(5, "CORRECTION", {"corrects_seq": 99}),
              ev(6, "CORRECTION", {"corrects_seq": 6}), ev(7, "CORRECTION", {"corrects_seq": True}),
              ev(8, "FACILITATOR", {"command": "stop", "args": {}}, actor="facilitator")]
    t = build(events)
    assert by_seq(t, 1)["fields"] == {"component": "agents.runtime", "next_action": "fallback decide"} and by_seq(t, 1)["seat"] == "MET"
    assert by_seq(t, 2)["fields"] == {"from": "running", "to": "stopped", "reason": "stopped_by_facilitator"}
    assert by_seq(t, 3)["fields"]["corrects_seq"] == 1 and by_seq(t, 3)["fields"]["target_valid"] is True
    assert by_seq(t, 1)["corrected_by"] == [3]                      # la correction n'efface rien : l'entrée visée est marquée
    for s in (4, 5, 6, 7):
        assert by_seq(t, s)["fields"]["corrects_seq"] is None and by_seq(t, s)["fields"]["target_valid"] is False
    assert t["links"] == [{"kind": "correction", "from_seq": 3, "to_seq": 1}]
    assert by_seq(t, 8)["fields"] == {"command": "stop", "extend_budget": None}


def test_missing_decision_after_error_is_not_inferred():
    t = build([inject(1), ev(2, "ERROR", {"component": "agents.runtime", "next_action": "not_recorded", "seat": "MET"})])
    assert [e["kind"] for e in t["entries"]] == ["INJECT", "ERROR"]          # aucune « décision perdue » fabriquée
    assert t["counts"]["entries_by_kind"] == {"ERROR": 1, "INJECT": 1}


def test_unrecorded_facts_are_declared_in_every_status():
    for t in (build([]), tl.build_timeline(None, SNAP, 3, verification=OK), tl.build_timeline([], SNAP, 3, verification=None)):
        assert t["unrecorded_notes"] == list(tl.UNRECORDED_NOTES) and "rejected_human_decision" in t["unrecorded_notes"]


def test_malformed_payloads_never_raise():
    weird = [ev(i, k, p) for i, (k, p) in enumerate([("DECISION", {"legal_basis": "x", "round": "1", "seat_code": 5}),
             ("BOARD", {"recipients": 1, "in_reply_to": 7}), ("INJECT", {"recipients": "a", "tags": 3}),
             ("SEAT", {"seat": None, "to": "x"}), ("CITATION_CHECK", {"decision_id": "d", "citations": "x"}),
             ("HUMAN", {"kind": "weird"}), ("STATE", None)], start=1)]
    weird.append({"seq": 8, "type": "DECISION", "payload": "not-a-dict"})
    t = build(weird, head=8)
    assert t["status"] == "available" and t["reason"] is None
    assert [e["kind"] for e in t["entries"]] == ["DECISION", "BOARD", "INJECT", "SEAT", "HUMAN", "STATE", "DECISION"]
    json.dumps(t)


# =========================================================================== 16.6 texte non fiable
def test_untrusted_text_is_sanitized_but_not_escaped():
    nasty = "<script>alert(1)</script>\x01\x00\n\t**bold** [x](javascript:1) ‮evil⁦ a​b c| d`e" + "z" * 400
    t = build([decision(1, action=nasty), inject(2, title=nasty, tags=[nasty], recipients=[nasty])])
    a = by_seq(t, 1)["untrusted_text"]["action"]["text"]
    assert "\x01" not in a and "\x00" not in a and "\n" not in a and "\t" not in a
    assert "‮" not in a and "⁦" not in a and "​" not in a     # contrôles bidi / invisibles retirés
    assert "<script>" in a and "**bold**" in a and "`" in a            # le texte N'EST PAS échappé ici (renderers)
    assert len(a) == 200


def test_zwnj_is_preserved_for_persian_text():
    t = build([decision(1, action="می‌خواهم")])
    assert "‌" in by_seq(t, 1)["untrusted_text"]["action"]["text"]


def test_sanitize_helpers():
    assert tl.sanitize("a\u0000b\r\nc") == "a b c" and tl.sanitize(None) == "" and tl.sanitize(5) == ""
    assert tl.short("   ", 10) is None and tl.short("abcdef", 3) == "abc"
    assert tl.untrusted("", 5) is None


def test_scripted_exercise_keeps_raw_values_and_never_claims_a_real_interaction():
    snap = {"institutions": [{"id": "i1", "code": "MET"}], "seats": [{"seat_id": "x", "code": "MET", "institution_id": "i1",
            "controller": "agent", "agent": {"model_profile": {"provider": "scripted"}}}]}
    t = build([decision(1, author="agent")], snap=snap, ai_mode="scripted")
    e = by_seq(t, 1)
    assert t["ai_mode"] == "scripted" and e["provider"] == "scripted"
    assert e["controller_at_act"] == "agent"          # valeur brute : « scripted » est porté par ai_mode/provider, jamais inventé
    assert t["seats"] == [{"code": "MET", "institution": "MET", "controller": "agent", "provider": "scripted"}]
    assert t["counts"]["entries_by_kind"] == {"DECISION": 1}       # aucun BOARD fabriqué


# =========================================================================== troncature
def test_truncation_is_deterministic_visible_and_balanced_not_a_prefix():
    events = [decision(i) for i in range(1, 11)]
    t = build(events, max_entries=4)
    assert t["truncated"] is True and [e["seq"] for e in t["entries"]] == [1, 2, 9, 10]      # début ET fin de l'exercice, jamais un préfixe
    tr = t["truncation"]
    assert {k: tr[k] for k in ("truncated", "kept", "omitted", "first_kept_seq", "last_kept_seq", "omitted_from_seq", "omitted_by_kind")} == {
        "truncated": True, "kept": 4, "omitted": 6, "first_kept_seq": 1, "last_kept_seq": 10, "omitted_from_seq": 3,
        "omitted_by_kind": {"DECISION": 6}}
    assert tr["policy"] == "balanced-2" and tr["cap"] == 4 and tr["omitted_ranges"] == [{"from_seq": 3, "to_seq": 8, "count": 6}]
    assert tr["omitted_by_seat"] == {"MET": 6} and tr["omitted_by_inject"] == {"inj-1": 6}
    assert t["as_of_seq"] == 10 and t["counts"]["candidates"] == 10 and t["counts"]["kept"] == 4 and t["counts"]["omitted"] == 6
    assert json.dumps(build(events, max_entries=4)) == json.dumps(t)


def test_truncation_boundary_at_max_and_max_plus_one():
    for n, trunc in ((5, False), (6, True)):
        t = build([decision(i) for i in range(1, n + 1)], max_entries=5)
        assert t["truncated"] is trunc and t["truncation"]["omitted"] == (1 if trunc else 0) and len(t["entries"]) == 5


def test_links_with_an_omitted_end_are_dropped_and_counted():
    events = [board(1, mtype="REQUEST", mid="r1"), board(2, "DPC", "MET", irt="r1", status="accepted", actor="human:Z"),
              board(3, "MET", "DPC", irt="r1"), board(4, "MET", "DPC")]
    t = build(events, max_entries=2)
    assert [e["seq"] for e in t["entries"]] == [1, 4] and t["links"] == []
    assert t["counts"]["links"] == 0 and t["counts"]["links_omitted"] == 2
    assert by_seq(t, 1)["fields"]["linked_replies"] == [2, 3]     # références par seq conservées (ledger)
    assert by_seq(t, 1)["omitted_refs"]["linked_replies"] == 2    # ... et signalées comme absentes de la sélection


def test_default_cap_applies_when_max_entries_is_absent_or_invalid():
    events = [decision(i) for i in range(1, tl.MAX_ENTRIES + 3)]
    for bad in (None, "abc", -1, 1.5, True):
        t = build(events, max_entries=bad)
        assert len(t["entries"]) == tl.MAX_ENTRIES and t["truncated"] and t["truncation"]["omitted"] == 2, bad
    assert tl.TIMELINE_VERSION == "timeline-1.1"
    assert set(tl.EVENT_TYPES) <= set(EventType.ALL) and set(tl.ENTRY_KINDS) <= set(tl.EVENT_TYPES)


# =========================================================================== durcissement (revues P1-1)
def test_a_facilitator_forged_deadline_expired_reason_is_not_a_takeover():
    """B1 : seul un SEAT écrit par `coord` vaut reprise après échéance ; un motif libre du facilitateur n'est qu'un seat_switch."""
    events = [ev(1, "SEAT", {"seat": "DPC", "from": "human", "to": "agent", "reason": "deadline_expired"}, actor="facilitator", seat_id="s-dpc"),
              ev(2, "DECISION", {"seat_code": "DPC"}, actor="seat:DPC")]
    t = build(events)
    assert by_seq(t, 1)["fields"]["reason_code"] is None and by_seq(t, 1)["fields"]["changes_seat_controller"] is True
    assert by_seq(t, 2)["seat_controller"] == "agent" and by_seq(t, 2)["controller_basis"] == "act_actor"   # DECISION sans author : classe d'acteur


def test_normal_deadline_takeover_is_marked_not_reported_as_a_conflict():
    """B2 : tâche humaine expirée -> l'agent joue l'activation alors que Seat.controller reste `human` : comportement nominal."""
    events = [ev(1, "HUMAN", {"task_id": "t", "kind": "expired", "fallback": "agent_takeover", "seat": "DPC"}, actor="coord", seat_id="s-dpc"),
              ev(2, "SEAT", {"seat": "DPC", "from": "human", "to": "agent", "reason": "deadline_expired"}, actor="coord", seat_id="s-dpc"),
              ev(3, "DECISION", {"seat_code": "DPC", "author": "agent", "status": "recorded"}, actor="seat:DPC"),
              ev(4, "DECISION", {"seat_code": "DPC", "author": "human", "status": "recorded"}, actor="human:Z")]
    t = build(events)
    d3, d4 = by_seq(t, 3), by_seq(t, 4)
    assert (d3["controller_at_act"], d3["controller_basis"], d3["seat_controller"], d3["controller_conflict"]) == (
        "agent", "deadline_takeover", "human", False)
    assert (d4["controller_at_act"], d4["seat_controller"], d4["controller_conflict"]) == ("human", "human", False)
    assert by_seq(t, 2)["fields"]["reason_code"] == "deadline_expired" and by_seq(t, 2)["fields"]["changes_seat_controller"] is False


def test_an_agent_act_on_a_human_seat_without_any_takeover_is_a_real_conflict():
    t = build([ev(1, "DECISION", {"seat_code": "DPC", "author": "agent"}, actor="seat:DPC")])
    assert by_seq(t, 1)["controller_conflict"] is True and by_seq(t, 1)["controller_basis"] == "act_author"


def test_seat_controller_on_a_seat_entry_is_the_value_before_the_switch():
    events = [ev(1, "SEAT", {"seat": "MET", "from": "agent", "to": "human", "reason": "seat_switch"}, actor="facilitator", seat_id="s-met"),
              ev(2, "SEAT", {"seat": "MET", "from": "human", "to": "agent", "reason": "seat_switch"}, actor="facilitator", seat_id="s-met")]
    t = build(events)
    assert by_seq(t, 1)["seat_controller"] == "agent" and by_seq(t, 2)["seat_controller"] == "human"


def test_a_seat_event_with_an_invalid_target_does_not_claim_a_controller_change():
    t = build([ev(1, "SEAT", {"seat": "MET", "from": "agent", "to": "robot", "reason": "seat_switch"}, actor="facilitator")])
    assert by_seq(t, 1)["fields"]["changes_seat_controller"] is False and by_seq(t, 1)["fields"]["to"] is None


def test_bound_cannot_exceed_the_verified_head():
    """B4 : un événement écrit entre verify() et la lecture (seq > head vérifiée) n'est jamais présenté comme vérifié."""
    events = [decision(1), decision(2), decision(3), decision(5)]
    v = {"ok": True, "checked": 3, "head_seq": 3}
    t = tl.build_timeline(events, SNAP, 5, verification=v)
    assert t["status"] == "unverified_partial" and t["reason"] == "beyond_verified_head"
    assert [e["seq"] for e in t["entries"]] == [1, 2, 3] and t["effective_to_seq"] == 3 and t["as_of_seq"] == 5
    assert tl.build_timeline(events, SNAP, 3, verification=v)["status"] == "available"        # borne = tête : complet
    ev_empty = tl.build_timeline([decision(1)], SNAP, 1, verification={"ok": True, "checked": 0, "head_seq": None})
    assert ev_empty["status"] == "unverified_partial" and ev_empty["entries"] == []         # tête vérifiée = 0


def test_anchor_or_signature_failures_leave_nothing_because_the_prefix_itself_is_suspect():
    events = [decision(1), decision(2)]
    for v in ({"ok": False, "first_bad_seq": 2, "anchor_mismatch": True}, {"ok": False, "first_bad_seq": 2, "signatures_ok": False}):
        t = tl.build_timeline(events, SNAP, 2, verification=v)
        assert t["status"] == "unverified" and t["entries"] == [] and t["reason"] == "anchor_or_signature_failure"
    # simple troncature de queue après la dernière ancre : la chaîne conservée est intacte
    t = tl.build_timeline(events, SNAP, 2, verification={"ok": False, "first_bad_seq": 3, "truncated_after_anchor": True})
    assert t["status"] == "unverified_partial" and len(t["entries"]) == 2


def test_status_edge_cases_first_bad_seq_one_and_bad_beyond_bound():
    ev3 = [decision(1), decision(2), decision(3)]
    t = tl.build_timeline(ev3, SNAP, 3, verification={"ok": False, "first_bad_seq": 1})
    assert t["status"] == "unverified_partial" and t["entries"] == [] and t["effective_to_seq"] == 0
    t = tl.build_timeline(ev3, SNAP, 2, verification={"ok": False, "first_bad_seq": 10})
    assert t["status"] == "unverified_partial" and t["effective_to_seq"] == 2     # l'échec reste visible même si rien n'est retiré
    assert tl.build_timeline(ev3, SNAP, -1, verification=OK)["status"] == "unavailable"


def test_events_none_wins_over_missing_verification():
    t = tl.build_timeline(None, SNAP, 3, verification=None)
    assert t["status"] == "unavailable" and t["reason"] == "no_event_source"


def test_unknown_enum_values_become_other_never_a_free_string():
    t = build([decision(1, author="Alice Dupont", status="Bob", outcome="x@y.z", confidence="Carol"),
               board(2, mtype="Dave", status="Erin", actor="seat:MET"),
               ev(3, "STATE", {"from": "Frank", "to": "Gina", "reason": "r"}),
               ev(4, "HUMAN", {"kind": "Hugo", "fallback": "Ines"}),
               decision(5, legal_basis=[{"chunk_id": "c", "check": "Jules", "reason": "Karl"}])])
    f = by_seq(t, 1)["fields"]
    assert (f["author"], f["status"], f["outcome"], f["confidence"]) == ("other", "other", "other", "other")
    assert by_seq(t, 2)["fields"]["msg_type"] == "other" and by_seq(t, 2)["fields"]["reply_status"] == "other"
    assert by_seq(t, 3)["fields"]["from"] == "other" and by_seq(t, 4)["fields"] == {"task_kind": "other", "fallback": "other"}
    assert (by_seq(t, 5)["fields"]["legal_basis"][0]["check"], by_seq(t, 5)["fields"]["legal_basis"][0]["reason"]) == ("other", "other")
    blob = json.dumps(t)
    for name in ("Alice", "Bob", "Carol", "Dave", "Erin", "Frank", "Gina", "Hugo", "Ines", "Jules", "Karl"):
        assert name not in blob
    assert (by_seq(t, 1)["controller_at_act"], by_seq(t, 1)["controller_basis"]) == ("agent", "act_actor")   # auteur hors liste : classe d'acteur


def test_lists_are_capped_with_visible_totals():
    many_basis = [{"chunk_id": f"c{i}", "check": "pass"} for i in range(50)]
    events = [inject(1, recipients=[f"S{i}" for i in range(300)], tags=[f"t{i}" for i in range(30)]),
              board(2, mtype="REQUEST", mid="r1")] + [check(10 + i, "d3", [True]) for i in range(80)] + \
             [board(100 + i, "DPC", "MET", irt="r1", actor="human:Z") for i in range(70)] + [decision(3, legal_basis=many_basis)]
    t = build(events, head=200)
    f1 = by_seq(t, 1)["fields"]
    assert len(f1["recipients"]) == tl.MAX_RECIPIENTS and f1["recipients_total"] == 300
    assert len(f1["tags"]) == tl.MAX_TAGS and f1["tags_total"] == 30
    d = by_seq(t, 3)["fields"]
    assert len(d["legal_basis"]) == tl.MAX_LEGAL_BASIS and d["legal_basis_total"] == 50
    assert len(d["citation_checks"]) == tl.MAX_REFS and d["citation_checks_total"] == 80
    r = by_seq(t, 2)["fields"]
    assert len(r["linked_replies"]) == tl.MAX_REFS and r["linked_replies_total"] == 70


def test_correction_pointing_to_an_unprojected_event_creates_no_link_and_is_not_counted_as_truncation():
    events = [ev(1, "TOOL_CALL", {"tool": "post"}), ev(2, "CORRECTION", {"corrects_seq": 1, "reason": "x"})]
    t = build(events)
    assert t["links"] == [] and t["counts"]["corrections_target_not_projected"] == 1 and t["counts"]["links_omitted"] == 0
    assert by_seq(t, 2)["fields"]["target_valid"] is True and by_seq(t, 2)["fields"]["target_projected"] is False
    assert not t["truncated"]


def test_correction_to_an_entry_omitted_by_truncation_is_dropped_and_counted():
    events = [decision(i) for i in range(1, 21)] + [ev(21, "CORRECTION", {"corrects_seq": 5})]
    t = build(events, max_entries=4)
    kept = [e["seq"] for e in t["entries"]]
    assert 21 in kept and 5 not in kept                 # la correction est prioritaire ; sa cible n'a pas de place
    assert t["links"] == [] and t["counts"]["links_omitted"] == 1
    f = by_seq(t, 21)["fields"]
    assert f["target_projected"] is True and f["target_shown"] is False and by_seq(t, 21)["omitted_refs"]["corrects"] is True
    full = build(events)                                # sans troncature la cible porte la marque de correction
    assert by_seq(full, 5)["corrected_by"] == [21] and by_seq(full, 21)["fields"]["target_shown"] is True


def test_reply_by_a_third_seat_is_flagged_not_hidden():
    events = [board(1, "MET", "DPC", "REQUEST", "r1"), board(2, "LOG", "MET", "INFO", "a", irt="r1", actor="human:Z")]
    assert build(events)["links"][0]["replier_is_addressee"] is False


def test_giant_strings_are_cut_before_cleaning_so_cost_stays_bounded():
    import time
    big = "é" * 5_000_000
    t0 = time.perf_counter()
    t = build([decision(1, action=big, rationale=big, legal_basis=[{"chunk_id": big, "article": big}] * 5),
               inject(2, title=big, recipients=[big] * 300, tags=[big] * 30)])
    assert time.perf_counter() - t0 < 2.0
    a = by_seq(t, 1)["untrusted_text"]["action"]
    assert len(a["text"]) == 200 and a["truncated"] is True and a["original_length"] == 5_000_000
    assert len(by_seq(t, 1)["fields"]["legal_basis"][0]["chunk_id"]) == tl.CODE_LIMIT


def test_malformed_structures_never_raise_and_never_look_complete():
    """Contrat « ne lève jamais » : chaque cas renvoie un statut explicite ou une projection, sans `projection_error`."""
    cases = [
        dict(events=[decision(1), ev(2, "CITATION_CHECK", {"decision_id": "d1", "citations": 5})], snap=SNAP),
        dict(events=[decision(1)], snap={"institutions": 5, "seats": 5}),
        dict(events=[decision(1)], snap={"institutions": [{"id": ["x"], "code": "A"}], "seats": [{"code": "A", "institution_id": {"a": 1}}]}),
        dict(events=[decision(1)], snap="not-a-dict"), dict(events=[decision(1)], snap=[1, 2]),
        dict(events=[ev(1, "INJECT", {"recipients": "x", "tags": {"a": 1}}), ev(2, "DECISION", {"legal_basis": {"a": 1}})], snap=SNAP),
        dict(events=[ev(1, "BOARD", {"msg_id": ["x"], "in_reply_to": {"a": 1}, "from": 5})], snap=SNAP),
        dict(events=[ev(1, "FACILITATOR", {"command": ["resume"], "args": "x"})], snap=SNAP),
        dict(events=[ev(1, "CORRECTION", {"corrects_seq": 10 ** 5000})], snap=SNAP),
        dict(events=[{"seq": 1, "type": "DECISION", "payload": ["x"], "actor": 7, "seat_id": ["y"]}], snap=SNAP),
        dict(events=(e for e in [decision(1), decision(2)]), snap=SNAP),
    ]
    for c in cases:
        t = build(c["events"], snap=c["snap"], head=2)
        assert t["reason"] != "projection_error", c
        json.dumps(t)
    for bad_events in (5, "abc", {"a": 1}, object()):
        t = tl.build_timeline(bad_events, SNAP, 2, verification=OK)
        assert t["status"] == "unavailable" and t["reason"] == "no_event_source"
    assert tl.build_timeline([decision(1)], SNAP, "x", verification=OK)["status"] == "unavailable"
    assert tl.build_timeline([decision(1)], SNAP, 1, verification="ok")["status"] == "unverified"


def test_unexpected_internal_failure_is_visible_not_an_empty_timeline(monkeypatch):
    monkeypatch.setattr(tl, "_seat_context", lambda snapshot: (_ for _ in ()).throw(RuntimeError("boom")))
    t = tl.build_timeline([decision(1)], SNAP, 1, verification=OK)
    assert t["status"] == "unavailable" and t["reason"] == "projection_error" and t["entries"] == []
    assert "boom" not in json.dumps(t)


# =========================================================================== relecture Opus n°2 : correctifs
def _seat_ev(seq, frm, to, reason, actor="coord"):
    return ev(seq, "SEAT", {"seat": "DPC", "from": frm, "to": to, "reason": reason}, actor=actor)


def test_deadline_takeover_covers_one_activation_only():
    """Reprise après échéance : seule l'activation reprise est exemptée ; un acte d'agent ultérieur sur un siège humain reste un conflit."""
    events = [_seat_ev(1, "human", "agent", "deadline_expired"), decision(2, "DPC"), decision(9, "DPC")]
    t = build(events)
    assert by_seq(t, 2)["controller_basis"] == "deadline_takeover" and by_seq(t, 2)["controller_conflict"] is False
    assert by_seq(t, 9)["controller_conflict"] is True            # hors fenêtre : aucun blanchiment


def test_takeover_window_closed_by_seat_switch_or_human_event():
    events = [_seat_ev(1, "human", "agent", "deadline_expired"), _seat_ev(3, "agent", "agent", "seat_switch", actor="facilitator"),
              _seat_ev(4, "agent", "human", "seat_switch", actor="facilitator"), decision(9, "DPC")]
    assert by_seq(build(events), 9)["controller_conflict"] is True
    events = [_seat_ev(1, "human", "agent", "deadline_expired"),
              ev(3, "HUMAN", {"seat": "DPC", "kind": "submitted", "task_id": "t"}, actor="human:A"), decision(5, "DPC")]
    e5 = by_seq(build(events), 5)
    assert e5["controller_conflict"] is True and e5["controller_basis"] != "deadline_takeover"


def test_ok_without_verified_head_is_not_available():
    for v in ({"ok": True}, {"ok": True, "head_seq": None}, {"ok": True, "head_seq": "2"}, {"ok": True, "head_seq": True},
              {"ok": True, "head_seq": 2 ** 60}):
        t = tl.build_timeline([decision(1)], SNAP, 1, verification=v)
        assert t["status"] == "unverified" and t["entries"] == [], v
    assert tl.build_timeline([decision(1)], SNAP, 1, verification={"ok": True, "checked": 1})["status"] == "available"  # checked = tête
    assert tl.build_timeline([decision(1)], SNAP, 1, verification={"ok": True, "checked": 1, "anchor_mismatch": "yes"})["status"] == "unverified"


def test_leading_blanks_do_not_erase_text_or_rationale():
    t = build([decision(1, action=" " * 900 + "Evacuer", rationale="\n" * 100 + "R")])
    e = by_seq(t, 1)
    assert e["fields"]["rationale_present"] is True
    assert e["untrusted_text"]["action"]["truncated"] is True and e["untrusted_text"]["action"]["original_length"] == 907
    t2 = build([decision(1, action="‮" * 900 + "X")])
    assert by_seq(t2, 1)["untrusted_text"]["action"]["truncated"] is True
