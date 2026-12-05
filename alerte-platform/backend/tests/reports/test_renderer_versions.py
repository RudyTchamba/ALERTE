"""Garde P1-D : modifier le code d'un moteur de rendu sans incrémenter sa version (`render/versions.py`) fait échouer ce test.

Procédure quand il échoue : (1) incrémenter RENDERER_VERSIONS[format] ; (2) copier la nouvelle empreinte affichée dans PINNED ci-dessous.
Les fins de ligne sont normalisées (LF) pour que le résultat soit identique sous Linux, macOS et Windows."""
from __future__ import annotations

import hashlib
import pathlib

from app.audit import timeline as tl
from app.reports.render import versions as rv

R = pathlib.Path(__file__).resolve().parents[2] / "app" / "reports" / "render"
SOURCES = {
    "md": ["markdown.py", "timeline_view.py"],
    "json": ["tabular.py"], "csv": ["tabular.py"], "xlsx": ["tabular.py"],
    "pdf": ["pdf.py", "timeline_view.py", "templates/report.html.j2", "print.css"],
}
PINNED = {
    "md": ("md-2", "5e8939e474847503"), "json": ("json-1", "d904b73e7525a273"), "csv": ("csv-1", "d904b73e7525a273"), "xlsx": ("xlsx-1", "d904b73e7525a273"), "pdf": ("pdf-2", "bb8dba92827bdf3c"),
}


FONTS = sorted((R / "fonts").glob("*")) if (R / "fonts").is_dir() else []


def digest(fmt: str) -> str:
    h = hashlib.sha256()
    for name in SOURCES[fmt]:
        h.update(name.encode() + b"\0" + (R / name).read_bytes().replace(b"\r\n", b"\n") + b"\0")
    if fmt in ("md", "pdf"):                                   # constantes de la chronologie lues par timeline_view
        h.update(repr((tl.ENTRY_KINDS, tl.EVENT_TYPES)).encode())
    if fmt == "pdf":                                           # polices embarquées dans le PDF
        for f in FONTS:
            h.update(f.name.encode() + b"\0" + hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()[:16]


def test_every_format_has_a_version_and_a_pinned_source_digest():
    assert set(rv.RENDERER_VERSIONS) == set(SOURCES) == set(PINNED)
    for fmt, (version, pin) in PINNED.items():
        assert rv.RENDERER_VERSIONS[fmt] == version, f"{fmt}: version changed to {rv.RENDERER_VERSIONS[fmt]}; update PINNED too (digest {digest(fmt)})"
        assert digest(fmt) == pin, f"{fmt}: renderer sources changed -> bump RENDERER_VERSIONS['{fmt}'] and set its PINNED digest to {digest(fmt)}"
