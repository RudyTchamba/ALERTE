"""Capacité « opérateur d'évaluation » (T3 en aveugle) : AUTORISATION CÔTÉ SERVEUR distincte des rôles de jeton.

Le rôle `owner` administre l'espace ; il ne donne PAS accès aux clés attendues des fixtures T3 ni aux résultats détaillés (qui
permettraient de reconstituer ce que le système évalué doit trouver). Cette capacité exige les DEUX : un jeton `owner` ET, dans l'en-tête
`X-Alerte-Eval-Operator`, une clé dont le SHA-256 égale `ALERTE_EVAL_OPERATOR_KEY_SHA256`. Comparaison à temps constant ; sans empreinte
configurée (ou invalide), personne n'est opérateur (échec fermé). Aucun nouveau rôle, aucune donnée stockée.
"""
from __future__ import annotations

import hashlib
import hmac
import re
from typing import Any

from fastapi import Depends, Request

from ..core.auth import Principal, require_role
from ..core.context import AppContext, get_ctx
from ..core.errors import Forbidden

HEADER = "X-Alerte-Eval-Operator"
_HEX64 = re.compile(r"[0-9a-fA-F]{64}")
OperatorRequired = "evaluation.operator_required"


def is_operator(p: Principal, request: Request, ctx: AppContext) -> bool:
    expected = (getattr(ctx.settings, "eval_operator_key_sha256", None) or "").strip()
    given = request.headers.get(HEADER) or ""
    if p.role != "owner" or not given or not _HEX64.fullmatch(expected):
        return False
    return hmac.compare_digest(hashlib.sha256(given.encode("utf-8")).hexdigest(), expected.lower())


def require_operator(request: Request, p: Principal = Depends(require_role("facilitator")), ctx: AppContext = Depends(get_ctx)) -> Principal:
    """Réponse UNIFORME (403 sans détail) quelle que soit la raison : jamais d'indice sur l'existence d'une fixture ni sur la configuration."""
    if not is_operator(p, request, ctx):
        raise Forbidden("evaluation operator capability required", code=OperatorRequired)
    return p


RESTRICTED = "restricted to the evaluation operator"
_KEEP_NOT_COMPUTED = ("metric", "status", "value", "passed", "reason", "threshold", "run_id", "run_at", "scenario_code")


def blind_result(operator: bool, res: Any) -> Any:
    """Résultat de métrique projeté à la SORTIE (le résultat stocké `eval_run.result` n'est jamais modifié).
    T3 : un non-opérateur ne voit que l'état. Valeur, compte numérateur/dénominateur, fixtures manquantes ou « nouvelles lacunes » seraient un
    ORACLE : modifier une lacune puis relancer révèle si son empreinte est attendue. Les autres métriques perdent seulement le condensat de
    scellé et les empreintes de lacunes du témoin négatif."""
    if operator or not isinstance(res, dict):
        return res
    if res.get("metric") == "T3":
        if res.get("status") == "computed":
            return {"metric": "T3", "status": "restricted", "value": None, "passed": None, "reason": RESTRICTED,
                    "threshold": res.get("threshold"), **{k: res[k] for k in ("run_id", "run_at", "scenario_code") if k in res}}
        return {k: res[k] for k in _KEEP_NOT_COMPUTED if k in res}
    out = {k: v for k, v in res.items() if k != "sealed_sha256"}
    if isinstance(out.get("gaps"), list):
        out["gaps"] = [{k: v for k, v in g.items() if k != "fingerprint"} if isinstance(g, dict) else g for g in out["gaps"]]
    return out
