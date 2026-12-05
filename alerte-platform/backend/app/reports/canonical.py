"""Textes CANONIQUES d'un rapport : constantes du moteur, sans dépendance (importées par l'assemblage ET par la projection publique).

Un rapport public ne reprend JAMAIS le texte stocké d'une section de méthodologie ou de limites : il le reconstruit à partir de ces
constantes (un contenu stocké plus ancien ou édité à la main ne peut donc rien y glisser). L'assemblage interne utilise les mêmes
constantes : une modification ici change les deux, de façon visible dans les tests d'or.
"""
from __future__ import annotations

import re

EVIDENCE_LEVELS = {
    "documented": "documented: rule + reviewed registry + negative search with no counter-evidence",
    "observed": "observed: coordinator signal during the simulation",
    "inferred": "inferred: rule on an incomplete/proposed registry, or signal alone",
    "hypothesis": "hypothesis: proposed by an agent alone, unconfirmed",
}
RULES = ["G1 orphaned responsibility", "G2 overlapping mandates", "G3 missing procedure", "G4 missing dependency",
         "G5 conflicting objectives", "G6 liability", "G7 inclusion", "G8 AI oversight", "G9 channel security", "G10 cross-border"]
NEGATIVE_SEARCH = ("An absence is tested by searching the exercise corpus. The result is one of: relevant passage found "
                   "(counter-evidence), possibly relevant passage found, no relevant passage retrieved, inconclusive, or unavailable. "
                   "A search never proves non-existence: with an incomplete corpus, a degraded search or uncalibrated thresholds "
                   "the result stays inconclusive.")
FINDINGS_VS_HYPOTHESES = "A finding requires at least one non-agent piece of evidence; an agent proposal alone remains a hypothesis (separate section)."
DEMAND_DERIVATION_NOTE = "`scenario_author` demands are expectations set by the scenario designer, never official obligations."
PRIOR_ORIGIN = "analyse antérieure"

AI_LABELS = {"scripted": "NO AI", "cassette": "REPLAY"}


def ai_label(ai_mode: str | None) -> str | None:
    if ai_mode == "ai":
        return None
    return AI_LABELS.get(ai_mode or "", "AI MODE UNDETERMINED")


def ai_notice(label: str | None) -> str | None:
    return f"Exercise labelled {label}: the agents are not live AI models." if label else None


# --- limites : lignes fixes (reprises à l'identique) et gabarits à paramètre borné
LIMIT_FICTITIOUS = "FICTITIOUS exercise: the scenario's events, figures and decisions are simulated; this is not a real alert."
LIMIT_NEGATIVE_LEXICAL = "Negative search is lexical/hybrid: a synonym or a document outside the corpus may be missed; human review required."
LIMIT_OCR = "Scanned documents: OCR quality may degrade extraction; the languages handled are those of the exercise knowledge bases."
LIMIT_PLAN = "Improvement plan recommendations are proposals, distinct from observed findings."
LIMIT_INTEGRITY = ("Integrity: any modification or tail deletion of the ledger is detectable from the last exported or published head; "
                   "an administrator controlling the database, anchors and signing key could rewrite the log (not \"tamper-proof\").")
LIMIT_GAPS_UNAVAILABLE = "The gaps service was unavailable: findings, hypotheses and improvement plan not assessed (never 0)."
LIMIT_SCORECARD = "Scorecard: \"not assessed\" dimensions (≠ 0)."


def limit_corpus(pct_text: str) -> str:
    return f"Corpus: expected/present document coverage {pct_text}; an absence is never proof of non-existence."


def limit_label(label: str, ai_mode: str | None) -> str:
    return f"Label {label}: exercise without a live AI model (mode {ai_mode}); signals from a no-AI mode never count as agent observations."


# Texte autorisé pour un paramètre : court, jeu de caractères restreint (jamais de texte libre venu d'un contenu édité)
_P = r"[A-Za-z0-9 _.,:;'()/\-]{0,120}"
LIMIT_PUBLIC_FIXED = frozenset({LIMIT_FICTITIOUS, LIMIT_NEGATIVE_LEXICAL, LIMIT_OCR, LIMIT_PLAN, LIMIT_INTEGRITY, LIMIT_GAPS_UNAVAILABLE,
                                LIMIT_SCORECARD})
LIMIT_PUBLIC_PATTERNS = (
    re.compile(r"Corpus: expected/present document coverage (?:\d{1,3}%|not provided); an absence is never proof of non-existence\."),
    re.compile(r"Label (?:NO AI|REPLAY|AI MODE UNDETERMINED): exercise without a live AI model \(mode [A-Za-z_]{0,20}\); "
               r"signals from a no-AI mode never count as agent observations\."),
    re.compile(r"INTEGRITY ALERT: ledger verification failed \(" + _P + r", first bad entry no\. (?:\d{1,12}|None)\)\."),
    re.compile(r"Decision timeline \(annex A5\): [a-z_]{1,40}(?: \([a-z_]{1,60}\))?(?:; truncated: not the complete timeline)?: never to be read as complete\."),
    re.compile(r"Metric T[12456]: not computed \(" + _P + r"\) — never counted as 0\."),
)
# Volontairement ABSENTS d'un rapport public : la ligne T3 (métrique d'évaluation) et « Mandate registry not fully reviewed… » (dépend des hypothèses).
