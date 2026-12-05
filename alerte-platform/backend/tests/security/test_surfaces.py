# ruff: noqa: F811
"""A8 — surfaces larges : `ExerciseOut.settings` en liste blanche par rôle, `get_gap` sans privilège par défaut."""
from __future__ import annotations

import inspect

import pytest

from app.core.db import session_scope
from app.gaps import service as gap_service
from app.simulation.models import Exercise
from tests.conftest import auth
from tests.security.test_isolation import w  # noqa: F401 (fixture)

API = "/api/v1"
SETTINGS = {"max_llm_calls": 5, "human_deadline_s": 60, "human_fallback": "agent", "delay_s": 2,
            "reform_mandates": [{"description": "SENTINEL-reform"}], "future_internal_key": "SENTINEL-future"}


def _seed(w):  # noqa: ANN001, ANN202
    with session_scope(w.ctx.session_factory) as s:
        s.get(Exercise, w.a1).settings = dict(SETTINGS)


def _tok(w, role, **kw):  # noqa: ANN001, ANN202
    r = w.client.post(f"{API}/tokens", json={"role": role, "exercise_id": w.a1, **kw}, headers=w.owner)
    assert r.status_code == 201, r.text
    return auth(r.json()["token"])


def test_exercise_settings_are_an_allow_list_per_role_on_every_read_path(w):
    _seed(w)
    obs, player = _tok(w, "observer"), _tok(w, "player")
    for who, expected in ((obs, {}), (player, {"human_deadline_s": 60})):
        one = w.client.get(f"{API}/exercises/{w.a1}", headers=who).json()["settings"]
        many = next(e for e in w.client.get(f"{API}/exercises", headers=who).json() if e["id"] == w.a1)["settings"]
        assert one == many == expected
        assert "SENTINEL" not in w.client.get(f"{API}/exercises/{w.a1}", headers=who).text
    for who in (w.owner, w.fac, w.aud1):
        assert w.client.get(f"{API}/exercises/{w.a1}", headers=who).json()["settings"] == SETTINGS


def test_get_gap_has_no_default_privilege():
    assert inspect.signature(gap_service.get_gap).parameters["role"].default is inspect.Parameter.empty
    with pytest.raises(TypeError):
        gap_service.get_gap(None, "ws", "gap")  # type: ignore[call-arg]


def test_internal_service_calls_name_their_role_explicitly():
    import pathlib
    src = pathlib.Path(gap_service.__file__).read_text(encoding="utf-8")
    assert "get_gap(session, workspace_id, gap_id)" not in src
