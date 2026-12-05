"""A7 — le `.env` est résolu de façon déterministe, indépendamment du répertoire de lancement. Fichiers SYNTHÉTIQUES uniquement."""
from __future__ import annotations

import pathlib

from app.agents import providers
from app.core import config
from app.core.config import Settings, default_env_file, get_settings

BACKEND = pathlib.Path(config.__file__).resolve().parents[2]


def test_default_is_the_backend_env_whatever_the_cwd(tmp_path, monkeypatch):
    monkeypatch.delenv("ALERTE_ENV_FILE", raising=False)
    for cwd in (tmp_path, BACKEND, BACKEND.parent, pathlib.Path("/")):
        monkeypatch.chdir(cwd)
        assert default_env_file() == BACKEND / ".env"


def test_explicit_file_is_used_and_a_stray_env_in_the_cwd_is_ignored(tmp_path, monkeypatch):
    real, stray = tmp_path / "chosen.env", tmp_path / "launch" / ".env"
    stray.parent.mkdir()
    real.write_text("ALERTE_LLM_MODEL=from-chosen\n", encoding="utf-8")
    stray.write_text("ALERTE_LLM_MODEL=from-stray-cwd\n", encoding="utf-8")
    monkeypatch.setenv("ALERTE_ENV_FILE", str(real))
    monkeypatch.delenv("ALERTE_LLM_MODEL", raising=False)
    monkeypatch.chdir(stray.parent)
    get_settings.cache_clear()
    assert get_settings().llm_model == "from-chosen"


def test_environment_variable_still_beats_the_file_and_a_missing_file_is_ignored(tmp_path, monkeypatch):
    f = tmp_path / "x.env"
    f.write_text("ALERTE_LLM_MODEL=file\n", encoding="utf-8")
    monkeypatch.setenv("ALERTE_ENV_FILE", str(f))
    monkeypatch.setenv("ALERTE_LLM_MODEL", "env")
    get_settings.cache_clear()
    assert get_settings().llm_model == "env"
    monkeypatch.setenv("ALERTE_ENV_FILE", str(tmp_path / "absent.env"))
    monkeypatch.delenv("ALERTE_LLM_MODEL")
    get_settings.cache_clear()
    assert get_settings().llm_model is None


def test_constructing_settings_directly_never_reads_a_dotenv(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("ALERTE_LLM_MODEL=leak\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ALERTE_LLM_MODEL", raising=False)
    assert Settings(data_dir=tmp_path / "d").llm_model is None


def test_provider_env_lookup_follows_the_same_file_and_cache_is_per_path(tmp_path, monkeypatch):
    a, b = tmp_path / "a.env", tmp_path / "b.env"
    a.write_text("ALERTE_LLM_A_BASE_URL=http://a/v1\n", encoding="utf-8")
    b.write_text("ALERTE_LLM_A_BASE_URL=http://b/v1\n", encoding="utf-8")
    monkeypatch.setenv("ALERTE_ENV_FILE", str(a))
    assert providers._env_file_value("ALERTE_LLM_A_BASE_URL") == "http://a/v1"
    monkeypatch.setenv("ALERTE_ENV_FILE", str(b))
    assert providers._env_file_value("ALERTE_LLM_A_BASE_URL") == "http://b/v1"   # même mtime possible : la clé de cache contient le chemin
