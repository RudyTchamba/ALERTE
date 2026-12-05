"""P1-B : lecture par lots, mémoire et cohérence de la borne sur des ledgers SYNTHÉTIQUES de plusieurs milliers d'événements (SQLite WAL temporaire).

Statut : AUTOMATED_TESTS_PASS (mécanique de lecture/sélection). Les mesures (temps, pic mémoire) ne valent que pour ce jeu synthétique.
`ALERTE_SCALE_N=20000 pytest tests/reports/test_timeline_scale.py -s` pour la mesure grande taille (affiche un tableau)."""
from __future__ import annotations

import json
import os
import time
import tracemalloc

import pytest
from sqlalchemy import update

from app.audit import timeline as tl
from app.audit.events import EventType, Visibility
from app.audit.ledger import Ledger
from app.audit.models import LedgerAnchor, LedgerEvent
from app.core.db import Base, make_engine, make_sessionmaker, session_scope
from app.evaluation.service import read_events
from app.reports import assemble as asm
from app.reports import service
from tests.evaluation.fakes import make_gap
from tests.reports.conftest import SNAPSHOT
from tests.reports.test_assemble import inputs

N = int(os.environ.get("ALERTE_SCALE_N", "3000"))
EX = "EXSCALE"


@pytest.fixture(scope="module")
def led(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("scale")
    eng = make_engine(f"sqlite:///{(tmp / 'l.sqlite').as_posix()}")
    Base.metadata.create_all(eng, tables=[LedgerEvent.__table__, LedgerAnchor.__table__])
    factory, ledger = make_sessionmaker(eng), Ledger(tmp / "anchors")
    seats = ("MET", "DPC", "LOG", "ANT")
    with session_scope(factory) as s:
        ledger.append(s, EX, EventType.SNAPSHOT, "system", {"snapshot_sha256": "a" * 64, "commitment_sha256": "b" * 64, "ai_mode": "scripted",
                                                           "readiness": {"big": "x" * 2000}}, visibility=Visibility.PUBLIC)
        for i in range(2, N + 1):
            seat = seats[i % 4]
            inj = f"inj-{(i * 8) // N + 1}"
            if i % 40 == 0:
                ledger.append(s, EX, EventType.INJECT, "coord", {"inject_ref": inj, "seq": i, "title": f"Inject {i}", "body": "B" * 1200,
                                                                 "recipients": list(seats), "tags": [], "fault_mode": "none"}, visibility=Visibility.PUBLIC)
            elif i % 3 == 0:
                ledger.append(s, EX, EventType.DECISION, f"seat:{seat}", {
                    "decision_id": f"d{i}", "seat_code": seat, "inject_ref": inj, "round": 1, "action": f"Action {i}", "action_code": "a",
                    "outcome": "act", "confidence": "high", "rationale": "R" * 800, "status": "recorded", "author": "agent",
                    "legal_basis": [{"chunk_id": f"c{j}", "article": "Art. 1", "quote": "Q" * 300, "check": "pass", "reason": "ok"} for j in range(3)]},
                    visibility=Visibility.PUBLIC)
            elif i % 11 == 0:
                ledger.append(s, EX, EventType.CITATION_CHECK, "system", {"decision_id": f"d{i - 2}", "citations": [{"pass": True, "quote": "Q" * 200}] * 3})
            else:
                ledger.append(s, EX, EventType.BOARD, f"seat:{seat}", {"msg_id": f"m{i}", "from": seat, "to": seats[(i + 1) % 4], "msg_type": "INFO",
                                                                      "body": "M" * 1500, "inject_ref": inj, "round": 1}, visibility=Visibility.PUBLIC)
    return factory, ledger


def _verify(factory, ledger):
    with session_scope(factory) as s:
        return ledger.verify(s, EX)


def test_batches_never_change_the_result_and_bound_is_respected(led):
    factory, ledger = led
    v = _verify(factory, ledger)
    assert v["ok"] and v["head_seq"] == N
    with session_scope(factory) as s:
        ref, err = service.read_timeline_events(s, EX, ledger, v["head_seq"], v["head_hash"])
        assert err is None and ref and all(e["seq"] <= N for e in ref)
        built = tl.build_timeline(ref, SNAPSHOT, v["head_seq"], head_hash=v["head_hash"], verification=v, ai_mode="scripted", max_entries=500)
        for batch in (1, 13, 500, 4999):
            got, err = service.read_timeline_events(s, EX, ledger, v["head_seq"], v["head_hash"], batch_size=batch)
            assert err is None and got == ref
        # la projection d'une liste réduite == celle des événements d'origine (mêmes lots, payload complet)
        full = [{"seq": e.seq, "type": e.type, "actor": e.actor, "seat_id": e.seat_id, "sim_time": e.sim_time, "real_time": e.real_time,
                 "payload": e.payload} for b in [list(ledger.read(s, EX, limit=N + 10, types=list(tl.EVENT_TYPES)))] for e in b]
        raw = tl.build_timeline(full, SNAPSHOT, v["head_seq"], head_hash=v["head_hash"], verification=v, ai_mode="scripted", max_entries=500)
    assert json.dumps(raw, sort_keys=True) == json.dumps(built, sort_keys=True)
    assert built["status"] == "available" and len(built["entries"]) == 500 and built["truncated"]
    assert built["entries"][0]["seq"] <= 3 and built["entries"][-1]["seq"] >= N - 3          # début ET fin de l'exercice


def test_event_appended_after_the_captured_head_is_ignored(led):
    factory, ledger = led
    v = _verify(factory, ledger)
    with session_scope(factory) as s:
        ref, _ = service.read_timeline_events(s, EX, ledger, v["head_seq"], v["head_hash"])
    try:
        with session_scope(factory) as s:
            ledger.append(s, EX, EventType.STATE, "coord", {"from": "completed", "to": "archived", "reason": "later"}, visibility=Visibility.PUBLIC)
        with session_scope(factory) as s:
            again, err = service.read_timeline_events(s, EX, ledger, v["head_seq"], v["head_hash"])
        assert err is None and again == ref and max(e["seq"] for e in again) <= v["head_seq"]
        # la tête a avancé : l'ancienne tête reste cohérente (événements <= tête immuables), la nouvelle borne aussi
        v2 = _verify(factory, ledger)
        assert v2["head_seq"] == N + 1
        with session_scope(factory) as s:
            new, err2 = service.read_timeline_events(s, EX, ledger, v2["head_seq"], v2["head_hash"])
        assert err2 is None and max(e["seq"] for e in new) == N + 1
    finally:
        with session_scope(factory) as s:      # retire l'événement de test (base temporaire du module) pour les tests suivants
            s.execute(__import__("sqlalchemy").delete(LedgerEvent).where(LedgerEvent.exercise_id == EX, LedgerEvent.seq == N + 1))


def test_changed_head_hash_is_reported_not_mixed(led):
    factory, ledger = led
    v = _verify(factory, ledger)
    with session_scope(factory) as s:
        assert service.read_timeline_events(s, EX, ledger, v["head_seq"], "f" * 64) == (None, "source_changed")


def test_interrupted_read_is_unavailable_never_a_short_complete_timeline(led):
    factory, ledger = led
    v = _verify(factory, ledger)

    class Boom:
        def __init__(self):
            self.calls = 0

        def read(self, *a, **kw):
            self.calls += 1
            if self.calls >= 3:
                raise RuntimeError("disk I/O error")
            return ledger.read(*a, **kw)

    with session_scope(factory) as s:
        evs, err = service.read_timeline_events(s, EX, Boom(), v["head_seq"], v["head_hash"], batch_size=100)
    assert evs is None and err == "source_read_failed"
    c = asm.assemble({**inputs([make_gap("a")]), "timeline_events": evs, "timeline_source_error": err,
                      "ledger": {"head_seq": v["head_seq"], "head_hash": v["head_hash"], "events": N, "verify": v}})
    assert c["decision_timeline"]["status"] == "unavailable" and c["decision_timeline"]["reason"] == "source_read_failed"


def test_corrupted_ledger_is_never_presented_as_available(led):
    factory, ledger = led
    with session_scope(factory) as s:
        old = s.scalar(__import__("sqlalchemy").select(LedgerEvent.payload).where(LedgerEvent.exercise_id == EX, LedgerEvent.seq == N // 2))
        s.execute(update(LedgerEvent).where(LedgerEvent.exercise_id == EX, LedgerEvent.seq == N // 2).values(payload={"tampered": True}))
    try:
        v = _verify(factory, ledger)
        assert not v["ok"] and v["first_bad_seq"] == N // 2
        with session_scope(factory) as s:
            evs, err = service.read_timeline_events(s, EX, ledger, v["head_seq"], v["head_hash"])
        t = tl.build_timeline(evs, SNAPSHOT, v["head_seq"], head_hash=v["head_hash"], verification=v, max_entries=500)
        assert t["status"] == "unverified_partial" and t["reason"] == "verification_failed" and t["effective_to_seq"] == N // 2 - 1
        assert max(e["seq"] for e in t["entries"]) < N // 2
    finally:
        with session_scope(factory) as s:
            s.execute(update(LedgerEvent).where(LedgerEvent.exercise_id == EX, LedgerEvent.seq == N // 2).values(payload=old))
    assert _verify(factory, ledger)["ok"]


def test_empty_ledger_and_wal_mode(tmp_path):
    eng = make_engine(f"sqlite:///{(tmp_path / 'e.sqlite').as_posix()}")
    Base.metadata.create_all(eng, tables=[LedgerEvent.__table__, LedgerAnchor.__table__])
    factory, ledger = make_sessionmaker(eng), Ledger(tmp_path / "a")
    with session_scope(factory) as s:
        assert s.connection().exec_driver_sql("PRAGMA journal_mode").scalar().lower() == "wal"
        v = ledger.verify(s, "NONE")
        assert service.read_timeline_events(s, "NONE", ledger, v["head_seq"], v["head_hash"]) == ([], None)
        assert service.read_report_events(s, "NONE", ledger) == []
        t = tl.build_timeline([], SNAPSHOT, v["head_seq"], verification=v)
    assert t["status"] == "available" and t["entries"] == [] and not t["truncated"]


@pytest.mark.skipif(N < 600, reason="le scénario suppose un plafond de 500 entrées dépassé")
def test_memory_and_time_new_path_vs_full_materialisation(led, capsys):
    """Compare l'ancien parcours (tous types, payload complet, liste complète) au nouveau (types filtrés, événements réduits, lots)."""
    factory, ledger = led
    v = _verify(factory, ledger)

    def old_path(s):
        events = read_events(s, EX, ledger)
        tle = [{"seq": e.seq, "type": e.type, "actor": e.actor, "seat_id": e.seat_id, "sim_time": e.sim_time, "real_time": e.real_time,
                "payload": e.payload} for e in ledger.read(s, EX, limit=N + 10, types=list(tl.EVENT_TYPES))]
        return events, tl.build_timeline(tle, SNAPSHOT, v["head_seq"], verification=v, max_entries=500)

    def new_path(s):
        events = service.read_report_events(s, EX, ledger)
        tle, _ = service.read_timeline_events(s, EX, ledger, v["head_seq"], v["head_hash"])
        return events, tl.build_timeline(tle, SNAPSHOT, v["head_seq"], verification=v, max_entries=500)

    res = {}
    for name, fn in (("ancien", old_path), ("nouveau", new_path)):
        with session_scope(factory) as s:
            tracemalloc.start()
            t0 = time.perf_counter()
            events, t = fn(s)
            dt = time.perf_counter() - t0
            cur, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            res[name] = (dt, peak, cur, len(events), len(json.dumps(t)), len(t["entries"]))
    with capsys.disabled():
        print(f"\n[P1-B mesure N={N}] (tracemalloc ; durées gonflées par le traçage ; hors `verify`, inchangé)")
        for k, (dt, peak, cur, ne, size, kept) in res.items():
            print(f"  {k:8s} t={dt:6.2f}s pic={peak / 1e6:7.2f} Mo résiduel={cur / 1e6:6.2f} Mo events_rapport={ne} json_chrono={size / 1e3:.0f} Ko entrées={kept}")
    assert res["nouveau"][1] < res["ancien"][1]                       # le pic baisse (payloads non retenus)
    assert res["nouveau"][4] == res["ancien"][4] and res["nouveau"][5] == res["ancien"][5] == 500   # même chronologie
