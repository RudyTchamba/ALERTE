"""Versions des moteurs de rendu : clé d'invalidation du cache des artefacts (P1-D).

Un artefact est dérivé du JSON du rapport par un moteur (`markdown`, `json`, `csv`, `openpyxl`, `weasyprint`/`basic`). Le cache était
indexé par `content_sha256` seul : un changement de rendu (libellés, gabarit, mise en page) laissait servir un ancien artefact.
Désormais l'artefact porte un TAMPON `moteur@version-du-format` (colonne existante `report_artifact.renderer`, aucune migration).

RÈGLE : toute modification du code d'un format DOIT incrémenter sa version ci-dessous. Le test `tests/reports/test_renderer_versions.py`
épingle l'empreinte des sources de chaque format et échoue tant que version et empreinte ne sont pas mises à jour ensemble.
(`tabular.py` est partagé par json/csv/xlsx : une modification de ce fichier incrémente les trois versions.)
Les bibliothèques qui peuvent modifier matériellement le rendu sont suivies à l'exécution : le tampon porte `+<empreinte 8 hex>` du
couple (paquet, version) de chacune (`LIB_DEPS`, explicable par `dependency_versions`). Mettre à jour l'une d'elles invalide donc le cache.
Un paquet ABSENT est consigné comme tel (jamais ignoré, jamais inventé). Les polices embarquées, le gabarit et la feuille de style sont
couverts par la garde de sources (tests). Markdown, JSON et CSV n'utilisent que du code interne et la bibliothèque standard : pas de suffixe.

Contrat API : le champ public `renderer` reste STABLE (`weasyprint` | `basic` | `openpyxl` | null) ; le tampon complet est exposé à part
dans `renderer_stamp`."""
from __future__ import annotations

import hashlib
from functools import lru_cache
from importlib import metadata

RENDERER_VERSIONS: dict[str, str] = {"md": "md-3", "json": "json-1", "csv": "csv-1", "xlsx": "xlsx-1", "pdf": "pdf-3"}
ENGINES: dict[str, str] = {"md": "markdown", "json": "json", "csv": "csv", "xlsx": "openpyxl"}   # `pdf` : choisi à l'exécution (weasyprint | basic)
SEPARATOR = "@"


# Dépendances RÉELLES de chaque moteur (vérifiées dans le code : pdf.py rend un gabarit Jinja2 puis soit WeasyPrint soit le repli `basic`, qui
# convertit ce même HTML ; tabular.py n'utilise qu'openpyxl pour xlsx). Une dépendance transitive ne figure ici que si elle agit sur les octets.
LIB_DEPS: dict[str, tuple[str, ...]] = {
    "weasyprint": ("weasyprint", "pydyf", "jinja2", "markupsafe", "fonttools", "pillow", "tinycss2", "cssselect2", "pyphen", "tinyhtml5"),
    "basic": ("jinja2", "markupsafe"),
    "openpyxl": ("openpyxl", "et-xmlfile", "lxml"),          # openpyxl écrit via lxml quand il est installé (octets différents sinon)
}


@lru_cache(maxsize=8)
def dependency_versions(engine: str) -> tuple[tuple[str, str | None], ...]:
    """((paquet, version | None si absent), …) pour un moteur : la matière du suffixe, lisible et reproductible."""
    out: list[tuple[str, str | None]] = []
    for pkg in LIB_DEPS.get(engine, ()):
        try:
            out.append((pkg, metadata.version(pkg)))
        except metadata.PackageNotFoundError:
            out.append((pkg, None))
    out += _runtime_facts(engine)
    return tuple(out)


def _runtime_facts(engine: str) -> list[tuple[str, str | None]]:
    """Faits d'exécution qui changent les octets sans changer une version de paquet pip : chemin d'écriture d'openpyxl (lxml ou non),
    version de Pango pour WeasyPrint. Limite assumée et documentée : HarfBuzz, fontconfig et zlib système ne sont pas versionnés ici."""
    facts: list[tuple[str, str | None]] = []
    try:
        if engine == "openpyxl":
            import openpyxl
            facts.append(("openpyxl.LXML", str(bool(openpyxl.LXML))))
        elif engine == "weasyprint":
            from weasyprint.text.ffi import pango
            facts.append(("pango", str(pango.pango_version())))
    except Exception:  # noqa: BLE001 - bibliothèque inutilisable : consigné comme absent, jamais inventé
        facts.append(("runtime:" + engine, None))
    return facts


def _lib_version(engine: str) -> str:
    deps = dependency_versions(engine)
    if not deps:
        return ""
    return "+" + hashlib.sha256(";".join(f"{p}=={v or 'absent'}" for p, v in deps).encode()).hexdigest()[:8]


def public_engine(fmt: str, stored: str | None) -> str | None:
    """Valeur STABLE du champ API `renderer` (contrat antérieur à P1-D) : le nom du moteur pour pdf/xlsx, null pour md/json/csv."""
    if fmt not in ("pdf", "xlsx") or not stored:
        return None
    name = stored.split(SEPARATOR, 1)[0]  # (la marque publique est en fin de tampon : sans effet ici)
    return name if name in ("weasyprint", "basic", "openpyxl") else None


PUBLIC_MARK = "~public-3"  # rendu produit à partir de la PROJECTION publique v2.1 (`reports/public.py`) ; `~public-1`/`~public-2` ne sont PLUS sûrs (v2 publiait encore des décomptes de métriques) ; absent = non projeté


def stamp(fmt: str, engine: str | None = None, *, public: bool = False) -> str:
    """Tampon attendu pour (format, moteur) : `moteur@version-du-format[+version-de-la-bibliothèque][~public-3]` ; `engine` est requis pour pdf."""
    e = engine or ENGINES[fmt]
    return f"{e}{SEPARATOR}{RENDERER_VERSIONS[fmt]}{_lib_version(e)}{PUBLIC_MARK if public else ''}"


def is_public_stamp(stored: str | None) -> bool:
    return bool(stored) and stored.endswith(PUBLIC_MARK)


def _base(s: str) -> str:
    return s.removesuffix(PUBLIC_MARK).split("+", 1)[0]


def is_current(fmt: str, stored: str | None, expected: str) -> bool:
    """Un artefact est à jour si son tampon est celui attendu. Exception : jamais de RÉGRESSION de moteur — un PDF produit par
    WeasyPrint à la version courante du FORMAT (quelle que soit la version de la bibliothèque) reste valable quand seul le repli `basic` est disponible dans l'environnement présent."""
    if stored is None:
        return False
    if stored == expected:
        return True
    if is_public_stamp(expected) != is_public_stamp(stored):
        return False  # jamais d'équivalence entre un rendu projeté (public) et un rendu non projeté
    return fmt == "pdf" and _base(expected) == f"basic{SEPARATOR}{RENDERER_VERSIONS['pdf']}" and _base(stored) == f"weasyprint{SEPARATOR}{RENDERER_VERSIONS['pdf']}"
