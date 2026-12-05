from __future__ import annotations

import pathlib

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture(autouse=True)
def _isolated_env_file(tmp_path, monkeypatch):
    """Aucun test ne lit le VRAI `backend/.env` : `ALERTE_ENV_FILE` pointe sur un fichier inexistant (ignoré) sauf test dédié."""
    from app.agents import providers
    from app.core.config import get_settings
    monkeypatch.setenv("ALERTE_ENV_FILE", str(tmp_path / "no-such.env"))
    providers._ENV_CACHE.clear()
    get_settings.cache_clear()
    yield
    providers._ENV_CACHE.clear()
    get_settings.cache_clear()


@pytest.fixture
def settings(tmp_path: pathlib.Path) -> Settings:
    return Settings(data_dir=tmp_path / "data", log_json=False, log_level="WARNING", llm_mode="scripted",
                    embed_provider="fixture", job_workers=2)


@pytest.fixture
def app(settings: Settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


def raw_token(app, role: str, *, exercise_id: str | None = "EX-TEST", seat_id: str | None = None) -> dict[str, str]:
    """Jeton inséré DIRECTEMENT en base (sans passer par POST /tokens) : sert aux tests de RÔLE (403) qui n'ont pas d'exercice réel.
    Par défaut lié à un exercice fictif ; `exercise_id=None` = ancien jeton non lié (inerte)."""
    from app.core.db import session_scope
    from app.workspaces import service as ws_service
    from app.workspaces.models import AccessToken, Workspace
    plain, h = ws_service.generate_token(role[:3])
    with session_scope(app.state.ctx.session_factory) as s:
        wid = s.query(Workspace.id).order_by(Workspace.created_at).first()[0]
        s.add(AccessToken(workspace_id=wid, role=role, label="test", token_hash=h, exercise_id=exercise_id, seat_id=seat_id))
    return {"Authorization": f"Bearer {plain}"}


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def owner(client: TestClient) -> dict[str, str]:
    """Espace + en-têtes du jeton propriétaire."""
    r = client.post("/api/v1/workspaces", json={"name": "Espace de test"})
    assert r.status_code == 201, r.text
    return auth(r.json()["owner_token"])


def make_workspace(client: TestClient, name: str) -> dict[str, str]:
    owner_token = None
    first = client.post("/api/v1/workspaces", json={"name": name})
    if first.status_code == 201:
        owner_token = first.json()["owner_token"]
    return auth(owner_token) if owner_token else {}
