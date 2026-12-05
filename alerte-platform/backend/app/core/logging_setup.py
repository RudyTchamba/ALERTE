"""Journalisation structurée (JSON sur stdout). Aucun jeton, clé d'API ni prompt complet dans les logs."""
from __future__ import annotations

import json
import logging
import re
import sys
from datetime import UTC, datetime

_SECRET = re.compile(r"(?i)(bearer\s+|basic\s+|(?:access_|refresh_|stream_|id_)?token=|api[_-]?key=|(?:client_)?secret=|pass(?:word|wd)=|[?&]key=)[A-Za-z0-9._~+/=%-]+")
# autres formes de secrets : identifiants dans une URL (`user:pass@hôte`), en-têtes (`x-api-key: …`, `Authorization: …`),
# paires JSON/dict (`"api_key": "…"`, `'token': '…'`, `"authorization": "…"`)
_URL_CRED = re.compile(r"(?i)((?<![a-z0-9+.-])[a-z][a-z0-9+.-]{0,31}://)[^/\s:@\"']+:[^/\s@\"']+@")  # bornes : pas de backtracking quadratique
_HEADER = re.compile(r"(?i)\b(x-api-key|api[_-]?key|authorization|proxy-authorization|password|passwd|token|secret|cookie|set-cookie)(\s*[:=]\s*)(?:(?:bearer|basic|token|digest)\s+)?[^\s,;\"'}]+")
_HEADER_SPACE = re.compile(r"(?i)\b(x-api-key|api-key)(\s+)(?!is\b|missing\b|not\b)[^\s,;\"'}]+")  # « api-key VALEUR » sans séparateur
_PAIR = re.compile(r"(?i)(\\?[\"'](?:[\w-]{0,40}(?:api[_-]?key|token|secret|password|authorization)[\w-]{0,40})\\?[\"']\s*:\s*)\\?[\"'][^\"']{0,2000}\\?[\"']")


def redact(text: str) -> str:
    """Masque les secrets d'un texte de journal (jetons, clés d'API, identifiants d'URL, en-têtes, paires JSON)."""
    text = _URL_CRED.sub(r"\1***@", text)
    text = _PAIR.sub(r'\1"***"', text)
    text = _HEADER.sub(r"\1\2***", text)
    text = _HEADER_SPACE.sub(r"\1\2***", text)
    return _SECRET.sub(r"\1***", text)


class RedactingFormatter(logging.Formatter):
    """Format texte (log_json=false) : le message et la trace d'exception sont masqués comme dans le format JSON."""

    def format(self, record: logging.LogRecord) -> str:
        return redact(super().format(record))


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        msg = redact(record.getMessage())
        payload = {
            "ts": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "msg": msg,
        }
        for key in ("request_id", "exercise_id", "job_id", "workspace_id"):
            if hasattr(record, key):
                v = getattr(record, key)
                payload[key] = redact(v) if isinstance(v, str) else v  # un champ `extra` peut aussi porter un secret
        if record.exc_info:
            payload["exc"] = redact(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def setup_logging(level: str = "INFO", as_json: bool = True) -> None:
    root = logging.getLogger()
    for h in list(root.handlers):
        root.removeHandler(h)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter() if as_json else RedactingFormatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root.addHandler(handler)
    root.setLevel(level.upper())
    logging.getLogger("uvicorn.access").addFilter(_AccessFilter())


class _AccessFilter(logging.Filter):
    """Masque les paramètres sensibles dans les journaux d'accès."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(redact(a) if isinstance(a, str) else a for a in record.args)
        return True
