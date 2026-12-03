"""Recherche hybride (doc 07 §7.3) : BM25 FTS5 + vecteurs, fusion RRF k=60, permissions strictes.

Garanties (testées) : (a) la portée n'est construite que par le backend ; (b) portée vide → aucun résultat ;
(c) pré-filtrage dans chaque moteur ; (d) revérification SQL de CHAQUE résultat contre la portée, violation signalée par
`on_scope_violation` ; (e) garde de rappel (rejeu exact NumPy) ; (f) `validity != replaced` par défaut.
"""
from __future__ import annotations

import dataclasses
import logging
import os
from collections.abc import Callable, Sequence
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.orm import Session, sessionmaker

from ..contracts import Embedder, Hit, LexicalIndex, SearchFilters, SearchScope, VectorIndex, normalize_language
from .indexes import NumpyExactIndex, count_scope_chunks, scope_conditions
from .models import Chunk, Document, DocumentVersion, KnowledgeBase
from .textproc import article_in_query, article_number, expand_query

log = logging.getLogger("alerte.knowledge.search")
security_log = logging.getLogger("alerte.security")
RRF_K = 60
CANDIDATES = 50
# Priorité à l'autorité de la source (après fusion RRF) : pour fonder une décision, un texte officiel passe devant un
# résumé d'organisation ou un article de presse à pertinence comparable. Rien n'est exclu, seul l'ordre change.
_AUTHORITY_BASE = {"official": 1.0, "unknown": 0.9, "summary": 0.8, "unofficial": 0.7, "not_found": 0.6}  # « unknown » = provenance non établie
# Les scores RRF sont très resserrés (le 1er et le 8e rang ne diffèrent que de ~10 %) : un coefficient multiplicatif de 0,7 à 1,0 ENTERRE un
# document « unofficial » même quand son passage est le meilleur résultat lexical (mesuré : loi 86/016 art. 3). L'amplitude est donc réglable
# (ALERTE_AUTHORITY_SPREAD, 0 = neutre, 1 = poids ci-dessus) ; défaut 0 (neutre) d'après l'évaluation : voir docs/knowledge-base/retrieval-evaluation.md.
AUTHORITY_SPREAD = float(os.environ.get("ALERTE_AUTHORITY_SPREAD", "0.0"))
AUTHORITY = {k: 1.0 - AUTHORITY_SPREAD * (1.0 - v) for k, v in _AUTHORITY_BASE.items()}

ViolationCallback = Callable[[dict[str, Any]], None]


def default_violation_callback(info: dict[str, Any]) -> None:
    security_log.error("SCOPE_VIOLATION", extra={"event": "SCOPE_VIOLATION", **{k: str(v) for k, v in info.items()}})


def rrf(rankings: Sequence[Sequence[str]], k: int = RRF_K, weights: Sequence[float] | None = None) -> dict[str, float]:
    scores: dict[str, float] = {}
    for i, ranking in enumerate(rankings):
        w = weights[i] if weights else 1.0
        for rank, cid in enumerate(ranking, start=1):
            scores[cid] = scores.get(cid, 0.0) + w / (k + rank)
    return scores


THESAURUS_WEIGHT = 0.5  # la liste élargie par le thésaurus complète la requête d'origine sans la dominer


class HybridSearchService:
    """Implémente `contracts.SearchService`. `with_replaced()` donne une variante pour exercices historiques."""

    def __init__(self, factory: sessionmaker[Session], lexical: LexicalIndex,
                 vector: VectorIndex | Callable[[str], VectorIndex] | None,
                 exact: bool, embedder: Embedder | None,
                 on_scope_violation: ViolationCallback | None = None, *, include_replaced: bool = False,
                 candidates: int = CANDIDATES) -> None:
        self._factory, self.lexical, self.vector, self.exact, self.embedder = factory, lexical, vector, exact, embedder
        self.on_scope_violation = on_scope_violation or default_violation_callback
        self.include_replaced, self.candidates = include_replaced, candidates

    def with_replaced(self) -> HybridSearchService:
        lexical = self.lexical
        if getattr(lexical, "include_replaced", True) is False:  # l'index lexical doit lui aussi inclure les textes remplacés
            lexical = type(lexical)(self._factory, include_replaced=True)  # type: ignore[call-arg]
        return HybridSearchService(self._factory, lexical, self.vector, self.exact, self.embedder,
                                   self.on_scope_violation, include_replaced=True, candidates=self.candidates)

    # ------------------------------------------------------------------ revérification SQL
    def _recheck(self, session: Session, ids: Sequence[str], scope: SearchScope, engine: str,
                 allowed_dvs: frozenset[str] | None, filters: SearchFilters | None,
                 report: ViolationCallback | None = None) -> list[dict]:
        """Ids ordonnés → lignes autoritatives de la base, hors portée ou hors filtre écartées."""
        if not ids:
            return []
        q = select(Chunk, Document.code, Document.validity, Document.doc_type, Document.reliability,
                   and_(*scope_conditions(scope)).label("in_scope")) \
            .join(DocumentVersion, DocumentVersion.id == Chunk.document_version_id) \
            .join(Document, Document.id == DocumentVersion.document_id).where(Chunk.id.in_(list(ids)))
        rows = {r[0].id: r for r in session.execute(q).all()}
        out: list[dict] = []
        for cid in ids:
            r = rows.get(cid)
            if r is None:  # entrée d'index périmée (chunk supprimé) : écartée
                log.warning("index périmé : chunk absent de la base", extra={"engine": engine})
                continue
            chunk, code, validity, doc_type, reliability, in_scope = r
            if not in_scope:
                (report or self.on_scope_violation)({"event": "SCOPE_VIOLATION", "engine": engine, "chunk_id": cid,
                                         "scope_hash": scope.scope_hash(), "workspace_id": scope.workspace_id,
                                         "purpose": scope.purpose, "seat_id": scope.seat_id})
                continue
            if validity == "replaced" and not self.include_replaced:
                continue
            if allowed_dvs is not None and chunk.document_version_id not in allowed_dvs:
                continue
            if filters and filters.article and article_number(chunk.article) != article_number(filters.article):
                continue
            if filters and filters.languages and normalize_language(chunk.language) not in {normalize_language(x) for x in filters.languages}:
                continue  # comparaison sur le code canonique : `FR`, `fr-FR`, `fra` valent `fr` ; `und` reste `und`
            out.append({"chunk": chunk, "code": code, "authority": AUTHORITY.get(reliability or "", 0.9)})
        return out

    def _narrow(self, session: Session, scope: SearchScope, filters: SearchFilters | None) -> frozenset[str] | None:
        """Les filtres ne peuvent que RESTREINDRE : sous-ensemble de versions (type de document)."""
        if not filters or not filters.doc_types:
            return None
        q = select(DocumentVersion.id).join(Document, Document.id == DocumentVersion.document_id) \
            .where(DocumentVersion.id.in_(list(scope.document_version_ids)), Document.doc_type.in_(list(filters.doc_types)))
        return frozenset(session.scalars(q).all())

    def _article_list(self, session: Session, scope: SearchScope, key: str, limit: int) -> list[str]:
        q = select(Chunk.id, Chunk.article).join(DocumentVersion, DocumentVersion.id == Chunk.document_version_id) \
            .join(Document, Document.id == DocumentVersion.document_id) \
            .where(*scope_conditions(scope), Chunk.article.is_not(None), Chunk.article.contains(key[:1])) \
            .order_by(Document.code, Chunk.document_version_id, Chunk.ordinal)
        if not self.include_replaced:
            q = q.where(Document.validity != "replaced")
        return [cid for cid, art in session.execute(q).all() if article_number(art) == key][:limit]

    # ------------------------------------------------------------------ recherche
    def search(self, scope: SearchScope, query: str, k: int = 5, *, filters: SearchFilters | None = None) -> list[Hit]:
        if scope.is_empty or not (query or "").strip() or k <= 0:
            return []  # deny-by-default
        cand = max(self.candidates, k)
        seen: set[str] = set()
        report = self.on_scope_violation

        def once(info: dict[str, Any]) -> None:  # une violation n'est signalée qu'une fois par recherche
            if info.get("chunk_id") not in seen:
                seen.add(info.get("chunk_id"))
                report(info)

        return self._search(scope, query, k, cand, filters, once)

    def _search(self, scope: SearchScope, query: str, k: int, cand: int, filters: SearchFilters | None,
                report: ViolationCallback) -> list[Hit]:
        with self._factory() as s:
            allowed_dvs = self._narrow(s, scope, filters)
            if allowed_dvs is not None and not allowed_dvs:
                return []
            lex = self._recheck(s, [c for c, _ in self.lexical.query(query, scope, cand)], scope, "lexical",
                                allowed_dvs, filters, report)
            expanded = expand_query(query)  # thésaurus de crise : liste SUPPLÉMENTAIRE, la requête d'origine garde son rang
            lex_x = self._recheck(s, [c for c, _ in self.lexical.query(expanded, scope, cand)], scope, "lexical",
                                  allowed_dvs, filters, report) if expanded != query else []
            dense, degraded, exact_guard, key = self._dense(s, scope, query, cand, allowed_dvs, filters, report)
            art_key = (filters.article if filters and filters.article else None) or article_in_query(query)
            art = self._recheck(s, self._article_list(s, scope, article_number(art_key) or "", cand), scope, "article",
                                allowed_dvs, filters, report) if art_key else []
            lex_ids, dense_ids, art_ids, x_ids = ([r["chunk"].id for r in lst] for lst in (lex, dense, art, lex_x))
            lists = [(x, w) for x, w in ((lex_ids, 1.0), (dense_ids, 1.0), (art_ids, 1.0), (x_ids, THESAURUS_WEIGHT)) if x]
            fused = rrf([x for x, _ in lists], weights=[w for _, w in lists])
            by_id = {r["chunk"].id: r for r in lex + dense + art + lex_x}
            fused = {c: v * by_id[c]["authority"] for c, v in fused.items()}
            if filters and filters.article:  # filtre exact : uniquement l'article demandé
                fused = {c: v for c, v in fused.items() if c in set(art_ids)}
            ranked = sorted(fused.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
            hits = []
            for cid, score in ranked:
                c, code = by_id[cid]["chunk"], by_id[cid]["code"]
                hits.append(Hit(
                    chunk_id=c.id, document_version_id=c.document_version_id, kb_id=c.kb_id, doc_code=code,
                    doc_title=c.doc_title, article=c.article, page=c.page_start, text=c.text, score=score,
                    snippet=c.text[:300],
                    signals={"lexical": lex_ids.index(cid) + 1 if cid in lex_ids else None,
                             "dense": dense_ids.index(cid) + 1 if cid in dense_ids else None,
                             "article": cid in art_ids, "authority": by_id[cid]["authority"],
                             "degraded": degraded, "exact_guard": exact_guard,
                             "embedder_key": key}))
            return hits

    def _dense(self, s: Session, scope: SearchScope, query: str, cand: int, allowed_dvs, filters, report=None):  # noqa: ANN001, ANN202
        """Renvoie (résultats revérifiés, dégradé, garde de rappel déclenchée, empreinte)."""
        if self.embedder is None or self.vector is None:
            return [], True, False, None
        vector_for = self.vector if (callable(self.vector) and not hasattr(self.vector, "query")) else None
        try:
            fp = self.embedder.ensure_fingerprint() if hasattr(self.embedder, "ensure_fingerprint") \
                else self.embedder.fingerprint
            qvec = self.embedder.embed([query])[0]
        except Exception as exc:  # noqa: BLE001 - serveur injoignable / mal configuré : lexical seul
            log.warning("embeddings indisponibles : recherche dégradée (%s)", type(exc).__name__)
            return [], True, False, None
        key = fp.key()
        compat = frozenset(s.scalars(select(KnowledgeBase.id).where(
            KnowledgeBase.id.in_(list(scope.kb_ids)), KnowledgeBase.workspace_id == scope.workspace_id,
            KnowledgeBase.embedder_key == key)).all())
        degraded = len(compat) < len(scope.kb_ids)  # certaines KB n'ont pas de vecteurs de CETTE empreinte : jamais mélangées
        if not compat:
            return [], True, False, key
        dscope = dataclasses.replace(scope, kb_ids=compat)
        # Index vectoriel INCOMPLET : on n'utilise pas le signal dense. Sinon seuls les documents déjà vectorisés reçoivent un rang
        # sémantique et dominent le classement (constaté pendant la construction du corpus : tous les résultats venaient du 1er document
        # vectorisé). Le mode dégradé (lexical seul) est signalé jusqu'à ce que tout le périmètre ait ses vecteurs.
        total = count_scope_chunks(s, dscope, include_replaced=self.include_replaced)
        have = count_scope_chunks(s, dscope, embedder_key=key, include_replaced=self.include_replaced)
        if have < total:
            log.info("index vectoriel incomplet (%s/%s) : recherche lexicale seule", have, total)
            return [], True, False, key
        vector = vector_for(key) if vector_for else self.vector
        exact = NumpyExactIndex(self._factory, key, self.include_replaced) if self.exact else None
        expected = min(cand, count_scope_chunks(s, dscope, embedder_key=key, include_replaced=self.include_replaced))
        guard = False
        try:
            raw = vector.query(qvec, dscope, cand)
        except Exception as exc:  # noqa: BLE001 - index défaillant : exact
            log.warning("index vectoriel en échec (%s) : rejeu exact", type(exc).__name__)
            raw, guard = [], True
        rows = self._recheck(s, [c for c, _ in raw], dscope, getattr(vector, "name", "vector"), allowed_dvs, filters, report)
        no_post_filter = not (filters and (filters.article or filters.languages))
        if (guard or (no_post_filter and len(rows) < expected)) and exact is not None \
                and getattr(vector, "name", "") != "numpy_exact":
            # garde de rappel : moins de résultats que la portée n'en contient → exact sur les embeddings SQLite
            guard = True
            rows = self._recheck(s, [c for c, _ in exact.query(qvec, dscope, cand)], dscope, "numpy_exact",
                                 allowed_dvs, filters, report)
        return rows, degraded, guard, key
