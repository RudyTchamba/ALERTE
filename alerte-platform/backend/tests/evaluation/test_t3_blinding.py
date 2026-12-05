"""A3 — T3 en aveugle : la clé attendue (`expected_gap_key` = empreinte d'une lacune) et les résultats détaillés ne sont accessibles
qu'à l'OPÉRATEUR d'évaluation : une capacité SERVEUR distincte des rôles (jeton `owner` + en-tête `X-Alerte-Eval-Operator` dont le SHA-256 égale
`ALERTE_EVAL_OPERATOR_KEY_SHA256`). Le rôle `owner` seul ne suffit pas ; sans empreinte configurée, personne n'est opérateur (échec fermé).

Aucune valeur n'est un oracle pour un non-opérateur : ni clé, ni condensat de scellé, ni étiquette, ni numérateur/dénominateur/valeur/
fixtures manquantes/« nouvelles lacunes » (modifier une lacune puis relancer T3 révélerait si son empreinte est attendue), ni réponse de scellement
(201/409 distinguerait « déjà attendue »). Le résultat STOCKÉ (`eval_run.result`) reste intact : la projection se fait à la sortie de l'API.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import pathlib

from sqlalchemy import select

from app.core.db import session_scope
from app.evaluation.eval_operator import HEADER
from app.evaluation.models import EvalRun
from tests.conftest import auth, raw_token
from tests.evaluation.fakes import fp, make_gap, seed_ledger

API = "/api/v1"
APP = pathlib.Path(__file__).resolve().parents[2] / "app"


def _setup(env):  # noqa: ANN001, ANN202
    KEY_A, KEY_B = fp("a"), fp("b")
    for key, label in ((KEY_A, "A"), (KEY_B, "B")):
        r = env.client.post(f"{API}/evaluation/fixtures", json={"scenario_code": "SC1", "expected_gap_key": key, "label": label}, headers=env.op)
        assert r.status_code == 201
    ex = env.exercise("EX3")
    seed_ledger(env.ctx, ex, start=dt.datetime.now(dt.UTC) + dt.timedelta(minutes=5))
    env.gaps.put(env.ws, ex, [make_gap("a"), make_gap("new")])
    return ex, KEY_A, KEY_B


def _tok(env, role):  # noqa: ANN001, ANN202
    if role in ("observer", "player"):   # (un observateur/joueur existe forcément lié à un exercice)
        return raw_token(env.client.app, role)
    r = env.client.post(f"{API}/tokens", json={"role": role}, headers=env.h)
    assert r.status_code == 201
    return auth(r.json()["token"])


def test_only_the_operator_sees_expected_gap_key_everywhere(env):
    ex, key_a, key_b = _setup(env)
    fac, aud = _tok(env, "facilitator"), _tok(env, "auditor")
    run = lambda h: env.client.post(f"{API}/evaluation/exercises/{ex}/run", params={"metric": "T3", "scenario_code": "SC1"}, headers=h)  # noqa: E731
    op_run = run(env.op).json()
    assert op_run["missed_fixtures"] == [{"expected_gap_key": key_b, "label": "B"}] and op_run["new_gaps"] and "sealed_sha256" in op_run
    own = env.client.get(f"{API}/evaluation/fixtures", params={"scenario_code": "SC1"}, headers=env.op).json()
    assert {r["expected_gap_key"] for r in own} == {key_a, key_b} and all("sealed_sha256" in r for r in own)
    # le propriétaire SANS la capacité d'opérateur est aveugle, comme les autres rôles
    for h in (env.h, fac, aud):
        rows = env.client.get(f"{API}/evaluation/fixtures", params={"scenario_code": "SC1"}, headers=h)
        assert rows.status_code == 200 and all(set(r) == {"id", "scenario_code", "sealed_at", "seal_valid"} for r in rows.json()) and rows.json()
        assert key_a not in rows.text and key_b not in rows.text and '"A"' not in rows.text and '"B"' not in rows.text
        latest = env.client.get(f"{API}/evaluation/exercises/{ex}", headers=h)
        t3 = latest.json()["metrics"]["T3"]
        assert latest.status_code == 200 and t3["status"] == "restricted" and t3["value"] is None and t3["passed"] is None
        assert not ({"numerator", "denominator", "missed_fixtures", "new_gaps", "new_gaps_count", "sealed_sha256"} & set(t3))
        assert key_b not in latest.text and key_a not in latest.text
    # exécution par un non-opérateur : même projection (pas de valeur, pas de compte)
    for h in (env.h, fac):
        res = run(h)
        assert res.status_code == 200 and res.json()["status"] == "restricted" and "value" in res.json() and res.json()["value"] is None
        assert not ({"numerator", "denominator", "missed_fixtures", "new_gaps", "sealed_sha256"} & set(res.json())) and key_b not in res.text
    # la valeur STOCKÉE n'est pas modifiée par la projection
    with session_scope(env.ctx.session_factory) as s:
        stored = s.scalars(select(EvalRun).where(EvalRun.metric == "T3")).all()
        assert stored and all(r.result["status"] == "computed" and r.result["missed_fixtures"][0]["expected_gap_key"] == key_b for r in stored)


def test_reports_never_carry_the_t3_result_even_after_an_operator_run(env):
    """Revue Opus : les rapports (internes) lisent les mesures via `ctx.services["evaluation"]`, qui n'a pas de capacité d'opérateur :
    T3 y est toujours « restreint » — sinon tout rôle pouvant générer un rapport lirait numérateur/dénominateur de T3 (oracle)."""
    ex, _a, _b = _setup(env)
    r = env.client.post(f"{API}/evaluation/exercises/{ex}/run", params={"metric": "T3", "scenario_code": "SC1"}, headers=env.op)
    assert r.json()["status"] == "computed"
    with session_scope(env.ctx.session_factory) as s:
        t3 = env.ctx.services["evaluation"].metrics(s, env.ws, ex)["T3"]
    assert t3["status"] == "restricted" and t3["value"] is None and t3["passed"] is None
    assert not {"numerator", "denominator", "missed_fixtures", "new_gaps", "sealed_sha256"} & set(t3)
    from app.reports import assemble as asm
    view = asm._metric_view(t3)
    assert view["status"] == "not_computed" and view["value"] is None and "numerator" not in view


def test_not_computed_t3_keeps_its_reason_but_never_fixture_details(env):
    ex = env.exercise("EX9")
    seed_ledger(env.ctx, ex)
    env.gaps.put(env.ws, ex, [make_gap("a")])
    r = env.client.post(f"{API}/evaluation/exercises/{ex}/run", params={"metric": "T3", "scenario_code": "NOPE"}, headers=env.h)
    assert r.json()["status"] == "not_computed" and r.json()["reason"].startswith("no sealed fixture")


def test_sealing_requires_the_operator_capability_and_answers_uniformly(env):
    fac = _tok(env, "facilitator")
    body = {"scenario_code": "SC1", "expected_gap_key": fp("a"), "label": "A"}
    url = f"{API}/evaluation/fixtures"
    assert env.client.post(url, json=body, headers=env.op).status_code == 201
    # fixture EXISTANTE et fixture INCONNUE : réponse identique pour tout non-opérateur (aucun oracle 201/409)
    fresh = {**body, "expected_gap_key": fp("zzz")}
    seen = set()
    for h in (env.h, fac, {**env.h, HEADER: "wrong-key"}, {**env.h, HEADER: ""}):
        for b in (body, fresh):
            r = env.client.post(url, json=b, headers=h)
            seen.add((r.status_code, r.json().get("error", {}).get("code") if isinstance(r.json(), dict) else None))
    assert len(seen) == 1 and next(iter(seen))[0] == 403, seen
    assert env.client.post(url, json=fresh, headers={**fac, HEADER: "op-key-synthetic-for-tests"}).status_code == 403   # la clé sans le rôle owner ne suffit pas
    assert env.client.post(url, json=fresh).status_code == 401
    assert env.client.post(url, json=body, headers=env.op).status_code == 409                                         # l'opérateur seul voit le conflit


def test_operator_capability_fails_closed_without_configured_digest(env):
    ctx = env.client.app.state.ctx
    for bad in (None, "", "not-hex", "ab" * 31):
        ctx.settings.eval_operator_key_sha256 = bad
        r = env.client.post(f"{API}/evaluation/fixtures", json={"scenario_code": "SC1", "expected_gap_key": fp("a"), "label": "A"}, headers=env.op)
        assert r.status_code == 403, bad
    ctx.settings.eval_operator_key_sha256 = hashlib.sha256(b"x").hexdigest().upper()      # empreinte en majuscules : acceptée
    ok = env.client.post(f"{API}/evaluation/fixtures", json={"scenario_code": "SC1", "expected_gap_key": fp("a"), "label": "A"},
                         headers={**env.h, HEADER: "x"})
    assert ok.status_code == 201


def test_negative_control_hides_gap_fingerprints_from_non_operators(env):
    ex = env.exercise("EX7")
    seed_ledger(env.ctx, ex)
    env.gaps.put(env.ws, ex, [make_gap("a")])
    run = lambda h: env.client.post(f"{API}/evaluation/exercises/{ex}/run", params={"metric": "negative_control"}, headers=h).json()  # noqa: E731
    assert run(env.op)["gaps"][0]["fingerprint"] == fp("a")
    assert "fingerprint" not in run(env.h)["gaps"][0] and fp("a") not in str(run(env.h))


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
