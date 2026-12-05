"""Volet B — T3 en aveugle : la clé attendue (`expected_gap_key` = empreinte d'une lacune) n'est montrée qu'au propriétaire.

Les rôles facilitateur/auditeur voient l'identifiant, l'étiquette et la validité du scellé, jamais la clé, le condensat du scellé ni
l'identité des « nouvelles lacunes » (leur nombre seulement : sinon la clé se déduit par complément avec la liste des lacunes).
Le résultat STOCKÉ (`eval_run.result`) reste intact : la projection se fait à la sortie de l'API.
"""
from __future__ import annotations

import datetime as dt
import pathlib

from sqlalchemy import select

from app.core.db import session_scope
from app.evaluation.models import EvalRun
from tests.conftest import auth
from tests.evaluation.fakes import fp, make_gap, seed_ledger

API = "/api/v1"
APP = pathlib.Path(__file__).resolve().parents[2] / "app"


def _setup(env):  # noqa: ANN001, ANN202
    KEY_A, KEY_B = fp("a"), fp("b")
    for key, label in ((KEY_A, "A"), (KEY_B, "B")):
        r = env.client.post(f"{API}/evaluation/fixtures", json={"scenario_code": "SC1", "expected_gap_key": key, "label": label}, headers=env.h)
        assert r.status_code == 201
    ex = env.exercise("EX3")
    seed_ledger(env.ctx, ex, start=dt.datetime.now(dt.UTC) + dt.timedelta(minutes=5))
    env.gaps.put(env.ws, ex, [make_gap("a"), make_gap("new")])
    return ex, KEY_A, KEY_B


def _tok(env, role):  # noqa: ANN001, ANN202
    r = env.client.post(f"{API}/tokens", json={"role": role}, headers=env.h)
    assert r.status_code == 201
    return auth(r.json()["token"])


def test_only_the_owner_sees_expected_gap_key_everywhere(env):
    ex, key_a, key_b = _setup(env)
    fac, aud = _tok(env, "facilitator"), _tok(env, "auditor")
    run = lambda h: env.client.post(f"{API}/evaluation/exercises/{ex}/run", params={"metric": "T3", "scenario_code": "SC1"}, headers=h)  # noqa: E731
    owner_run = run(env.h).json()
    assert owner_run["missed_fixtures"] == [{"expected_gap_key": key_b, "label": "B"}]  # propriétaire : inchangé
    for h in (fac, aud):
        text_fixtures = env.client.get(f"{API}/evaluation/fixtures", params={"scenario_code": "SC1"}, headers=h)
        assert text_fixtures.status_code == 200
        rows = text_fixtures.json()
        assert {r["label"] for r in rows} == {"A", "B"} and all("expected_gap_key" not in r and r["seal_valid"] and "sealed_sha256" not in r for r in rows)
        assert key_a not in text_fixtures.text and key_b not in text_fixtures.text
        latest = env.client.get(f"{API}/evaluation/exercises/{ex}", headers=h)
        assert key_b not in latest.text and latest.json()["metrics"]["T3"]["missed_fixtures"] == [{"label": "B"}]
        assert latest.json()["metrics"]["T3"]["numerator"] == 1  # les comptes restent
    # exécution par un facilitateur : la réponse est projetée, la valeur et les comptes sont conservés
    fac_run = run(fac)
    assert fac_run.status_code == 200 and key_b not in fac_run.text
    assert fac_run.json()["missed_fixtures"] == [{"label": "B"}] and fac_run.json()["value"] == 0.5
    # ni l'empreinte des « nouvelles lacunes » ni le condensat du scellé (dérivé de la clé) ne sortent vers un non-propriétaire
    assert "sealed_sha256" not in fac_run.json() and "new_gaps" not in fac_run.json() and fac_run.json()["new_gaps_count"] == 1
    assert "sealed_sha256" in owner_run and owner_run["new_gaps"] and all("fingerprint" in g for g in owner_run["new_gaps"])
    # scellement par un facilitateur : la réponse ne renvoie pas la clé
    sealed = env.client.post(f"{API}/evaluation/fixtures", json={"scenario_code": "SC2", "expected_gap_key": fp("c"), "label": "C"}, headers=fac)
    assert sealed.status_code == 201 and "expected_gap_key" not in sealed.json() and fp("c") not in sealed.text
    # le propriétaire voit toujours tout
    own = env.client.get(f"{API}/evaluation/fixtures", params={"scenario_code": "SC1"}, headers=env.h).json()
    assert {r["expected_gap_key"] for r in own} == {key_a, key_b}
    # la valeur STOCKÉE n'est pas modifiée par la projection
    with session_scope(env.ctx.session_factory) as s:
        stored = s.scalars(select(EvalRun).where(EvalRun.metric == "T3")).all()
        assert stored and all(r.result["missed_fixtures"][0]["expected_gap_key"] == key_b for r in stored)


def test_observer_and_player_cannot_reach_evaluation_at_all(env):
    ex, _a, _b = _setup(env)
    for role in ("observer", "player"):
        h = _tok(env, role)
        assert env.client.get(f"{API}/evaluation/fixtures", params={"scenario_code": "SC1"}, headers=h).status_code == 403
        assert env.client.get(f"{API}/evaluation/exercises/{ex}", headers=h).status_code == 403
        assert env.client.get(f"{API}/scorecard/exercises/{ex}", headers=h).status_code == 403


def test_expected_gap_key_exists_only_in_the_evaluation_module():
    """Ni module de gaps, d'agents, de simulation, de rapports ni de prompts ne connaît la clé attendue."""
    hits = {p.relative_to(APP).parts[0] for p in APP.rglob("*") if p.is_file() and p.suffix in (".py", ".md", ".txt", ".yaml", ".yml", ".j2", ".json")
            and "expected_gap_key" in p.read_text(encoding="utf-8", errors="ignore")}
    assert hits == {"evaluation"}, hits
