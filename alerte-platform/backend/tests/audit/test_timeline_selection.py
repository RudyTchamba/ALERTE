"""Durcissement post-P1 : sélection équilibrée au-delà du plafond (P1-A) et réduction mémoire équivalente (P1-B).

Statut : AUTOMATED_TESTS_PASS sur ledgers SYNTHÉTIQUES. Ne prouve PAS le comportement avec de vrais agents (NOT TESTED)."""
from __future__ import annotations

import gzip
import json
import pathlib
import random

import pytest

from app.audit import timeline as tl
from tests.audit.test_timeline import SNAP, board, build, by_seq, decision, ev, inject

ORACLE = pathlib.Path(__file__).parent / "timeline_oracle_v1_0.json.gz"
NEW_TRUNC_KEYS = ("policy", "cap", "selected_by_rule", "anchors_omitted", "omitted_by_seat", "omitted_by_seat_total", "omitted_by_inject",
                  "omitted_by_inject_total", "omitted_ranges", "omitted_ranges_total")


def legacy(t):
    """Sortie de timeline-1.0 : retire UNIQUEMENT les clés additives de timeline-1.1."""
    t = json.loads(json.dumps(t))
    t["timeline_version"] = "x"
    for k in NEW_TRUNC_KEYS:
        t["truncation"].pop(k, None)
    for e in t["entries"]:
        e.pop("omitted_refs", None)
        e["fields"].pop("target_shown", None)
    return json.dumps(t, sort_keys=True)


def seqs(t):
    return [e["seq"] for e in t["entries"]]


# =========================================================================== oracle : aucun changement sans troncature
def test_output_is_unchanged_versus_timeline_1_0_below_the_cap_for_raw_and_reduced_events():
    d = json.load(gzip.open(ORACLE))
    assert len(d["cases"]) == 16 and {len(c["events"]) for c in d["cases"]} >= {0, 1, 499, 500}
    for c, exp in zip(d["cases"], d["expected"], strict=True):
        for evs in (c["events"], [tl.reduce_event(e) for e in c["events"]]):
            got = tl.build_timeline(evs, d["snapshot"], c["as_of"], verification=c["verification"], head_hash="h" * 64,
                                    snapshot_sha256="s" * 64, ai_mode="ai", max_entries=500)
            assert legacy(got) == legacy(exp), c["id"]
            assert got["timeline_version"] == "timeline-1.1" and exp["timeline_version"] == "timeline-1.0"


def test_reduced_events_give_identical_output_even_when_truncated_and_on_fuzzed_hostile_payloads():
    d = json.load(gzip.open(ORACLE))
    for c in d["cases"][::3]:
        raw = tl.build_timeline(c["events"], d["snapshot"], c["as_of"], verification=c["verification"], max_entries=40)
        red = tl.build_timeline([tl.reduce_event(e) for e in c["events"]], d["snapshot"], c["as_of"], verification=c["verification"], max_entries=40)
        assert json.dumps(raw, sort_keys=True) == json.dumps(red, sort_keys=True), c["id"]
    rnd = random.Random(7)
    junk = [None, 3, 2.5, True, "x", "", " ", [1], {"a": 1}, "‮", "é" * 500, float("inf")]
    types = list(tl.EVENT_TYPES) + ["LLM_CALL", "ZZZ", 5, None]
    events = []
    for i in range(1, 400):
        t = rnd.choice(types)
        payload = {k: rnd.choice(junk) for k in ("seat", "seat_code", "from", "to", "msg_id", "decision_id", "author", "status", "title", "action",
                                                 "rationale", "legal_basis", "citations", "in_reply_to", "corrects_seq", "args", "replacement",
                                                 "recipients", "tags", "kind", "command", "reason", "round")}
        if rnd.random() < .2:
            payload = rnd.choice(junk)
        events.append({"seq": i if rnd.random() > .02 else rnd.choice(junk), "type": t, "actor": rnd.choice(["coord", "seat:MET", "human:Z", None, 4]),
                       "seat_id": rnd.choice([None, "s-met", 3]), "payload": payload, "real_time": rnd.choice(junk), "sim_time": rnd.choice(junk)})
    for cap in (3, 25, 500):
        a = tl.build_timeline(events, SNAP, 399, verification={"ok": True, "checked": 399, "head_seq": 399}, max_entries=cap)
        b = tl.build_timeline([tl.reduce_event(e) for e in events], SNAP, 399, verification={"ok": True, "checked": 399, "head_seq": 399}, max_entries=cap)
        assert a["reason"] != "projection_error" and json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def test_reduce_event_drops_sensitive_fields_but_keeps_what_the_projection_reads():
    r = tl.reduce_event(board(1))
    assert "body" not in r["payload"] and "BODY-SECRET" not in json.dumps(r)
    d = tl.reduce_event(decision(2, rationale="SECRET-RATIONALE", prompt="PROMPT", legal_basis=[{"chunk_id": "c", "quote": "Q", "article": "A"}, 4]))
    assert "SECRET-RATIONALE" not in json.dumps(d) and "PROMPT" not in json.dumps(d) and d["payload"]["rationale"] == "x"
    assert d["payload"]["legal_basis"] == [{"chunk_id": "c", "article": "A", "check": None, "reason": None}]
    assert tl.reduce_event("x") == "x" and tl.reduce_event({"seq": 1, "type": "LLM_CALL", "payload": {"a": 1}}) == {
        "seq": 1, "type": "LLM_CALL", "actor": None, "seat_id": None, "sim_time": None, "real_time": None}


# =========================================================================== sélection
def mixed(n, seats=("MET", "DPC", "LOG"), injects=3):
    out = []
    for i in range(1, n + 1):
        seat = seats[i % len(seats)]
        inj = f"inj-{(i * injects) // (n + 1) + 1}"
        out.append(decision(i, seat=seat, inject_ref=inj) if i % 3 == 0 else board(i, seat, seats[(i + 1) % len(seats)], "INFO"))
    return out


@pytest.mark.parametrize("n,cap", [(0, 500), (1, 500), (100, 500), (499, 500), (500, 500), (501, 500), (800, 500), (3000, 500), (50, 10)])
def test_cap_is_never_exceeded_and_truncation_is_consistent(n, cap):
    t = build(mixed(n), max_entries=cap, head=n if n else 0)
    tr, c = t["truncation"], t["counts"]
    assert len(t["entries"]) == min(n, cap) and c["candidates"] == n and tr["kept"] + tr["omitted"] == n
    assert t["truncated"] is (n > cap) and tr["truncated"] is t["truncated"] and tr["policy"] == ("balanced-2" if n > cap else "all")
    assert seqs(t) == sorted(set(seqs(t)))
    if tr["omitted_ranges_total"] <= tl.MAX_RANGES:
        assert sum(r["count"] for r in tr["omitted_ranges"]) == tr["omitted"]
    else:
        assert len(tr["omitted_ranges"]) == tl.MAX_RANGES
    assert sum(tr["omitted_by_kind"].values()) == tr["omitted"]


def test_selection_is_deterministic_and_independent_of_input_order():
    events = mixed(1200)
    base = json.dumps(build(events, max_entries=500), sort_keys=True)
    for seed in range(5):
        shuffled = events[:]
        random.Random(seed).shuffle(shuffled)
        assert json.dumps(build(shuffled, max_entries=500), sort_keys=True) == base
    assert json.dumps(build([tl.reduce_event(e) for e in events], max_entries=500), sort_keys=True) == base


def test_800_events_keep_beginning_middle_and_end_not_a_prefix():
    t = build(mixed(800), max_entries=500)
    kept = seqs(t)
    assert len(kept) == 500 and kept[0] <= 5 and kept[-1] >= 795                      # début ET fin de l'exercice
    third = [sum(1 for s in kept if lo < s <= lo + 267) for lo in (0, 267, 534)]
    assert min(third) >= 80                                                           # aucune période privilégiée ni sacrifiée
    assert t["truncation"]["omitted_from_seq"] <= 800 and t["truncation"]["last_kept_seq"] >= 795


def test_significant_events_are_never_sampled_away_while_room_remains():
    events = mixed(900) + [ev(901, "CORRECTION", {"corrects_seq": 7}), ev(902, "ERROR", {"seat": "MET", "component": "llm", "next_action": "x"}),
                           ev(903, "STATE", {"from": "running", "to": "completed", "reason": "end"}),
                           decision(904, author="fallback"), decision(905, status="not_verified"),
                           board(906, "MET", "DPC", "OBJECTION"), board(907, "DPC", "MET", "INFO", irt="m6", status="refused"),
                           ev(908, "SEAT", {"seat": "DPC", "from": "agent", "to": "human", "reason": "seat_switch"}, actor="facilitator"),
                           ev(909, "FACILITATOR", {"command": "pause", "args": {}}, actor="facilitator"), inject(910, "inj-9")]
    t = build(events, max_entries=100)
    kept = set(seqs(t))
    assert set(range(901, 911)) <= kept
    assert by_seq(t, 901)["omitted_refs"]["corrects"] is (7 not in kept) and by_seq(t, 901)["fields"]["target_shown"] is (7 in kept)
    full = build(events)                                  # sans plafond : quels événements sont de structure / correction / erreur
    hard = {e["seq"] for e in full["entries"] if e["kind"] in ("CORRECTION", "ERROR", "SEAT", "FACILITATOR", "STATE", "INJECT")}
    assert hard <= kept                                  # aucun événement de structure n'est sacrifié
    # les indices « à examiner » (ici : conflits de contrôleur du jeu de test) peuvent déborder : ils sont échantillonnés ET comptés
    assert t["truncation"]["anchors_omitted"] > 0 and t["truncation"]["omitted"] == len(full["entries"]) - 100


def test_first_and_last_decision_of_every_seat_are_kept():
    events = mixed(1500, seats=("MET", "DPC", "LOG", "ANT", "ZZZ"))
    t = build(events, max_entries=60)
    by_seat = {}
    for e in events:
        if e["type"] == "DECISION":
            by_seat.setdefault(e["payload"]["seat_code"], []).append(e["seq"])
    kept = set(seqs(t))
    for seat, lst in by_seat.items():
        assert lst[0] in kept and lst[-1] in kept, seat


def test_final_decisions_concentrated_at_the_end_are_represented():
    events = [board(i, "MET", "DPC", "INFO") for i in range(1, 1001)] + [decision(i, seat="DPC") for i in range(1001, 1051)]
    t = build(events, max_entries=100)
    kept = seqs(t)
    assert sum(1 for s in kept if s > 1000) >= 20 and kept[-1] == 1050


def test_one_inject_holding_most_decisions_does_not_starve_the_others():
    events = [decision(i, seat="MET", inject_ref="inj-big") for i in range(1, 901)]
    events += [decision(901 + i, seat="MET", inject_ref=f"inj-small-{i}") for i in range(3)]
    t = build(events, max_entries=60)
    small = [e for e in t["entries"] if (e["inject_ref"] or "").startswith("inj-small")]
    assert len(small) >= 2                              # une strate (siège, inject) minuscule n'est pas écrasée par la plus grosse


def test_replies_keep_their_request_when_there_is_room_and_missing_refs_are_flagged():
    events = []
    for k in range(60):
        base = len(events)
        events.append(board(base + 1, "MET", "DPC", "REQUEST", mid=f"r{k}"))
        events.append(board(base + 2, "DPC", "MET", "INFO", irt=f"r{k}", status="accepted", actor="human:Z"))
        events += [board(base + 3 + j, "LOG", "MET", "INFO") for j in range(5)]
    t = build(events, max_entries=80, head=len(events))
    kept = set(seqs(t))
    assert len(kept) <= 80
    checked = 0
    for e in t["entries"]:
        r = e["omitted_refs"]
        f = e["fields"]
        if e["kind"] == "BOARD" and f["in_reply_to"] and f["in_reply_to_resolved"]:
            checked += 1
            target_seq = next(ev_["seq"] for ev_ in events if ev_["payload"]["msg_id"] == f["in_reply_to"])
            assert (target_seq in kept) is (not r["in_reply_to"])               # le drapeau reflète exactement la sélection
    assert checked >= 5                                                             # des réponses sont bien retenues : la boucle n'est pas vide
    shown_pairs = {(ln["from_seq"], ln["to_seq"]) for ln in t["links"]}
    assert all(a in kept and b in kept for a, b in shown_pairs)
    assert t["counts"]["links"] + t["counts"]["links_omitted"] == 60


def test_anchors_overflowing_the_cap_are_spread_and_counted_never_silent():
    events = [ev(i, "STATE", {"from": "running", "to": "paused", "reason": "r"}) for i in range(1, 101)]
    t = build(events, max_entries=10)
    assert len(t["entries"]) == 10 and t["truncation"]["anchors_omitted"] >= 90 - 10 and t["truncation"]["omitted"] == 90
    assert t["entries"][0]["seq"] == 1 and t["entries"][-1]["seq"] == 100


@pytest.mark.parametrize("cap", [0, 1, 2, 3, 5])
def test_tiny_caps_do_not_crash_and_respect_the_bound(cap):
    t = build(mixed(40), max_entries=cap)
    assert len(t["entries"]) == min(cap, 40) and t["reason"] != "projection_error"


def test_spread_and_stratified_edge_cases():
    assert tl._spread([], 3) == [] and tl._spread([1, 2, 3], 0) == [] and tl._spread([1, 2, 3], 1) == [1]
    assert tl._spread([1, 2, 3], 5) == [1, 2, 3] and tl._spread(list(range(10)), 2) == [0, 9] and tl._spread(list(range(10)), 3) == [0, 4, 9]
    entries = [{"seq": i, "seat": "A" if i < 5 else "B", "inject_ref": "x"} for i in range(10)]
    assert tl._stratified(entries, 0) == [] and len(tl._stratified(entries, 1)) == 1 and len(tl._stratified(entries, 10)) == 10
    got = tl._stratified(entries, 4)
    assert len(got) == 4 and {e["seat"] for e in got} == {"A", "B"}


def test_source_error_makes_the_timeline_unavailable_with_a_distinct_reason():
    for reason in tl.SOURCE_ERRORS:
        t = tl.build_timeline([decision(1)], SNAP, 1, verification={"ok": True, "checked": 1, "head_seq": 1}, source_error=reason)
        assert t["status"] == "unavailable" and t["reason"] == reason and t["entries"] == []
    t = tl.build_timeline([decision(1)], SNAP, 1, verification={"ok": True, "checked": 1, "head_seq": 1}, source_error="bogus")
    assert t["status"] == "available"                    # une valeur hors liste blanche est ignorée


def test_iterable_events_are_accepted_and_a_failing_source_is_never_presented_as_complete():
    def failing():
        yield decision(1)
        raise RuntimeError("disk")
    t = tl.build_timeline(failing(), SNAP, 1, verification={"ok": True, "checked": 1, "head_seq": 1})
    assert t["status"] == "unavailable" and t["reason"] == "projection_error" and t["entries"] == []
    ok = tl.build_timeline((e for e in [decision(1), decision(2)]), SNAP, 2, verification={"ok": True, "checked": 2, "head_seq": 2})
    assert seqs(ok) == [1, 2]


# =========================================================================== correctifs issus de la revue (R1, R2, R4)
def test_a_stratum_with_a_single_place_keeps_its_last_decision():
    entries = [{"seq": i, "seat": "A", "inject_ref": f"i{i // 10}"} for i in range(30)]            # 3 strates de 10
    got = tl._stratified(entries, 3)
    assert sorted(e["seq"] for e in got) == [9, 19, 29]                                         # la position finale de chaque strate
    got = tl._stratified(entries, 2)                                                            # moins de places que de strates
    assert len(got) == 2 and all(e["seq"] in (9, 19, 29) for e in got)


def test_the_final_decision_of_every_seat_and_inject_survives_a_tight_cap():
    events = []
    for inj in range(1, 6):
        events += [decision(len(events) + 1 + j, seat="MET", inject_ref=f"inj-{inj}") for j in range(60)]
    t = build(events, max_entries=60)
    finals = {max(e["seq"] for e in t["entries"] if e["inject_ref"] == f"inj-{inj}") for inj in range(1, 6)}
    assert finals == {60 * inj for inj in range(1, 6)}                                          # position finale du siège sur chaque inject


def test_ordinary_entries_always_keep_a_share_when_anchors_overflow():
    anchors = [ev(i, "STATE", {"from": "running", "to": "paused", "reason": "r"}) for i in range(1, 201)]
    t = build(anchors + [board(200 + i, "MET", "DPC", "INFO") for i in range(1, 301)], max_entries=100)
    assert len(t["entries"]) == 100 and sum(1 for e in t["entries"] if e["kind"] == "BOARD") >= 10      # ≥ 10 % : jamais 100 % d'ancres
    assert t["truncation"]["anchors_omitted"] > 0


def test_intrinsic_review_flags_are_served_before_controller_conflicts():
    assert tl._anchor_rank(build([board(1, "MET", "DPC", "OBJECTION")], head=1)["entries"][0]) == 3
    conflict = {"kind": "BOARD", "fields": {}, "controller_conflict": True}
    assert tl._anchor_rank(conflict) == 4
    events = mixed(900)
    events[449] = board(450, "MET", "DPC", "OBJECTION")                       # ni première, ni dernière entrée : seule la règle to_review la retient
    t = build(events, max_entries=100)
    assert 450 in seqs(t) and t["truncation"]["selected_by_rule"].get("to_review", 0) >= 1
    assert t["truncation"]["selected_by_rule"].get("controller_conflict", 0) > 0


def test_first_and_last_entries_are_always_shown_even_when_anchors_overflow():
    for n, cap in ((219, 79), (300, 40), (1000, 100), (50, 10)):
        t = build(mixed(n), max_entries=cap)
        assert seqs(t)[0] == 1 and seqs(t)[-1] == n, (n, cap)
    anchors = [ev(i, "STATE", {"from": "running", "to": "paused", "reason": "r"}) for i in range(1, 400)]
    t = build(anchors + [board(400, "MET", "DPC", "INFO")], max_entries=30)
    assert seqs(t)[0] == 1 and seqs(t)[-1] == 400


def test_corrected_by_omitted_count_is_exact_without_and_with_display_cap():
    events = [decision(1)] + [board(1 + i, "MET", "DPC", "INFO") for i in range(1, 200)]
    total = tl.MAX_REFS + 10
    events += [ev(300 + i, "CORRECTION", {"corrects_seq": 1}) for i in range(total)]
    t = build(events, max_entries=40)
    first = by_seq(t, 1)
    kept = set(seqs(t))
    expected = sum(1 for i in range(total) if 300 + i not in kept)
    assert expected > 0 and first["omitted_refs"]["corrected_by"] == expected                      # branche non nulle réellement exercée
    unbounded = build(events[:50] + [ev(300, "CORRECTION", {"corrects_seq": 1})])
    assert by_seq(unbounded, 1)["omitted_refs"]["corrected_by"] == 0


def test_first_and_last_entries_survive_a_flood_of_corrections_and_errors():
    events = [decision(1)] + [ev(1 + i, "CORRECTION", {"corrects_seq": 1}) for i in range(1, 300)] + [board(301, "MET", "DPC", "INFO")]
    t = build(events, max_entries=40, head=301)
    assert seqs(t)[0] == 1 and seqs(t)[-1] == 301 and len(t["entries"]) == 40
