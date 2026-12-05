from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.audit.events import EventType, Visibility
from app.contracts import Hit
from app.core.canonical_json import canonical_sha256
from app.gaps.commitment import snapshot_hash
from tests.conftest import auth
from tests.gaps import helpers as H

API = "/api/v1"


class FakeKnowledge:
    def __init__(self) -> None:
        self.chunks: dict[str, dict] = {}
        self.kinds: dict[str, str] = {"KB1": "national", "KBG": "global_practices"}
        self.languages = ["fr"]
        self.cov: dict[str, Any] = {"ratio": 1.0, "expected": 2, "present": 2, "missing": []}

    def add(self, chunk_id: str, dv: str, kb_id: str = "KB1", text: str = "t", language: str | None = "fr") -> None:
        self.chunks[chunk_id] = {"id": chunk_id, "document_version_id": dv, "kb_id": kb_id, "text": text, "article": "1",
                                 "language": language}

    def get_chunk(self, session, chunk_id):  # noqa: ANN001, ANN201
        if chunk_id in self.chunks:
            return self.chunks[chunk_id]
        if chunk_id.startswith("NB-"):
            return {"id": chunk_id, "language": "fr", "text": "", "kb_id": "KB1", "document_version_id": chunk_id[3:]}
        d = next((d for d in self.search_docs() if d["chunk_id"] == chunk_id), None)  # passage connu de la recherche factice
        return {"id": chunk_id, "language": d["lang"], "text": "", "kb_id": d["kb"], "document_version_id": d["dv"]} if d else None

    search_docs = staticmethod(lambda: [])  # remplacé par la fixture `env` (lie la recherche factice à la KB factice)

    @staticmethod
    def term_roots(text: str) -> frozenset[str]:
        return frozenset(w for w in "".join(ch if ch.isalnum() else " " for ch in (text or "").lower()).split() if len(w) >= 2)

    def kb_overview(self, session, workspace_id, kb_id):  # noqa: ANN001, ANN201
        return {"kind": self.kinds.get(kb_id, "national"), "languages": self.languages}

    def coverage(self, session, workspace_id, kb_ids):  # noqa: ANN001, ANN201
        return self.cov

    def document_meta(self, session, dv):  # noqa: ANN001, ANN201
        return {"code": dv}


class FakeSearch:
    """Corpus en mémoire : un document répond à une requête si l'un de ses mots-clés y figure ; respecte la portée."""

    def __init__(self) -> None:
        self.docs: list[dict[str, Any]] = []
        self.neighbour_degraded = False  # True : le signal dense est indisponible (recherche lexicale seule)
        self.neighbours = True  # comme un index dense réel : renvoie TOUJOURS des voisins (sans rapport) quand le périmètre n'est pas vide
        self.calls: list[tuple[str, frozenset, str]] = []

    def add(self, chunk_id: str, dv: str, keywords: list[str], score: float = 0.9, kb_id: str = "KB1", lang: str = "fr",
            lex: int | None = 1, dense: int | None = 1, degraded: bool = False, text: str | None = None) -> None:
        """`lex`/`dense` = rangs dans chaque liste (`None` = absent de la liste) ; `degraded` = signal dense indisponible."""
        self.docs.append({"chunk_id": chunk_id, "dv": dv, "kw": keywords, "score": score, "kb": kb_id, "lang": lang, "lex": lex,
                          "dense": dense, "degraded": degraded, "text": text if text is not None else " ".join(keywords)})

    def search(self, scope, query, k=5, *, filters=None):  # noqa: ANN001, ANN201
        assert scope.purpose == "analyst"
        self.calls.append((query, scope.document_version_ids, scope.purpose))
        langs = filters.languages if filters and filters.languages else None
        out = []
        for d in self.docs:
            if d["dv"] not in scope.document_version_ids or d["kb"] not in scope.kb_ids:
                continue
            if langs and d["lang"] not in langs:
                continue
            if any(w in query.lower() for w in d["kw"]):
                out.append(Hit(chunk_id=d["chunk_id"], document_version_id=d["dv"], kb_id=d["kb"], doc_code="DOC", doc_title="t",
                               article="1", page=1, text=d["text"], score=d["score"], snippet="extrait",
                               signals={"lexical": d["lex"], "dense": d["dense"], "degraded": d["degraded"]}))
        if self.neighbours and (not langs or "fr" in langs):
            for dv in sorted(scope.document_version_ids):
                out.append(Hit(chunk_id=f"NB-{dv}", document_version_id=dv, kb_id=sorted(scope.kb_ids)[0], doc_code="DOC", doc_title="t",
                               article="1", page=1, text="passage sans rapport", score=0.01, snippet="voisin",
                               signals={"lexical": None, "dense": None if self.neighbour_degraded else 1,
                                        "degraded": self.neighbour_degraded}))
        return out[:k]


@pytest.fixture
def knowledge() -> FakeKnowledge:
    return FakeKnowledge()


@pytest.fixture
def search() -> FakeSearch:
    return FakeSearch()


class Env:
    """Banc d'essai : client, jetons, snapshot/ledger factices d'exercice."""

    def __init__(self, app, client, owner, knowledge, search):  # noqa: ANN001
        self.app, self.client, self.owner, self.knowledge, self.search = app, client, owner, knowledge, search
        self.ctx = app.state.ctx
        self.ws = client.get(f"{API}/workspaces/current", headers=owner).json()["id"]

    def token(self, role: str, **kw) -> dict[str, str]:
        r = self.client.post(f"{API}/tokens", json={"role": role, **kw}, headers=self.owner)
        assert r.status_code == 201, r.text
        return auth(r.json()["token"])

    def put_exercise(self, exercise_id: str, snap: dict, events: list[tuple[str, dict, dict]] | None = None, *,
                     commitment: str | None = None, sha: str | None = None, ws: str | None = None) -> dict:
        snap = {**snap, "workspace_id": ws or self.ws, "exercise": {**snap["exercise"], "id": exercise_id}}
        snap.setdefault("registry_states", {i: "reviewed_complete" for i in H.INST.values()})
        real_sha = canonical_sha256(snap)
        ev_sha = snapshot_hash(snap)
        with self.ctx.session_factory() as s:
            s.execute(text("DELETE FROM exercise_snapshot WHERE exercise_id = :e"), {"e": exercise_id})
            s.execute(text("INSERT INTO exercise_snapshot (exercise_id, payload, payload_sha256) VALUES (:e, :p, :h)"),
                      {"e": exercise_id, "p": json.dumps(snap), "h": sha or real_sha})
            led = self.ctx.services["ledger"]
            led.append(s, exercise_id, EventType.SNAPSHOT, "system", {"snapshot_sha256": ev_sha,
                                                                     "commitment_sha256": commitment, "ai_mode": "ai", "readiness": {}})
            for typ, payload, kw in events or []:
                led.append(s, exercise_id, typ, kw.get("actor", "coord"), payload, seat_id=kw.get("seat_id"),
                           visibility=kw.get("visibility", Visibility.AUDIT))
            s.commit()
        return snap

    def uncalibrated(self) -> None:
        """Comportement LIVRÉ : aucune calibration → la recherche négative reste `inconclusive`."""
        self.ctx.services.pop("negative_calibration", None)

    def detect(self, exercise_id: str, headers: dict | None = None):  # noqa: ANN201
        return self.client.post(f"{API}/exercises/{exercise_id}/detect-gaps", headers=self.owner if headers is None else headers)

    def gaps(self, headers: dict | None = None, **params: Any) -> list[dict]:
        r = self.client.get(f"{API}/gaps", params=params, headers=self.owner if headers is None else headers)
        assert r.status_code == 200, r.text
        return r.json()


@pytest.fixture
def env(app, knowledge, search):  # noqa: ANN001
    with TestClient(app) as c:
        r = c.post(f"{API}/workspaces", json={"name": "A"})
        owner = auth(r.json()["owner_token"])
        ctx = app.state.ctx
        knowledge.search_docs = lambda: search.docs
        ctx.services["negative_calibration"] = H.TEST_CALIBRATION  # profil SYNTHÉTIQUE de test (mécanique), pas une calibration
        ctx.services["knowledge"] = knowledge
        ctx.services["search"] = search
        ctx.services["exercise_guard"] = lambda session, p, ex: None
        # table du module simulation : schéma minimal contractuel (sans FK vers `exercise`) pour ces tests
        with ctx.engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
            conn.exec_driver_sql("DROP TABLE IF EXISTS exercise_snapshot")
            conn.exec_driver_sql("CREATE TABLE exercise_snapshot (exercise_id TEXT PRIMARY KEY, payload TEXT, payload_sha256 TEXT)")
            conn.exec_driver_sql("PRAGMA foreign_keys=ON")
        yield Env(app, c, owner, knowledge, search)
