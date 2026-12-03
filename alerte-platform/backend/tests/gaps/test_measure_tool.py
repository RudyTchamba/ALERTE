"""D2-mes : l'outil de mesure est strictement en lecture seule et déclare BLOQUÉE une calibration sans effectifs suffisants."""
from __future__ import annotations

import hashlib
import importlib.util
import sqlite3
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "measure_negative_search.py"
spec = importlib.util.spec_from_file_location("measure_negative_search", SCRIPT)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def test_copy_db_never_modifies_the_source(tmp_path):
    src = tmp_path / "src.sqlite"
    db = sqlite3.connect(src)
    db.execute("CREATE TABLE t (x TEXT)")
    db.execute("INSERT INTO t VALUES ('a')")
    db.commit()
    db.close()
    before = hashlib.sha256(src.read_bytes()).hexdigest()
    dst = tmp_path / "copy.sqlite"
    tool.copy_db(src, dst)
    assert hashlib.sha256(src.read_bytes()).hexdigest() == before
    c = sqlite3.connect(dst)
    c.execute("INSERT INTO t VALUES ('b')")  # écrire dans la COPIE est sans effet sur l'original
    c.commit()
    c.close()
    assert hashlib.sha256(src.read_bytes()).hexdigest() == before
    assert sqlite3.connect(f"file:{src}?mode=ro", uri=True).execute("SELECT count(*) FROM t").fetchone()[0] == 1


def test_wilson_and_split_are_deterministic():
    assert tool.wilson(0, 0) is None
    lo, hi = tool.wilson(0, 2)
    assert lo == 0.0 and 0.6 < hi < 0.7  # 0/2 : (0.00, 0.66), jamais « 0 % certain »
    assert tool.wilson(95, 100)[0] > 0.88
    assert tool.split_of("act_a") == tool.split_of("act_a") and {tool.split_of(f"a{i}") for i in range(20)} == {"dev", "test"}


def test_small_samples_and_missing_dense_are_reported_as_blocked():
    case = {"kind": "positive", "split": "dev", "action_code": "a", "verdict": "inconclusive", "dense_available": False,
            "max_term_coverage": 0.9, "best_lexical_rank": 1, "best_dense_rank": None, "excluded_by_language": {}}
    good = {"term_coverage": 0.9, "lexical_rank": 1, "dense_rank": None}
    out = {"cases": [{**case, "top_hits": [good]}, {**case, "kind": "ablation", "max_term_coverage": 0.1,
                                                   "top_hits": [{"term_coverage": 0.9, "lexical_rank": 40, "dense_rank": None},
                                                                {"term_coverage": 0.1, "lexical_rank": 1, "dense_rank": None}]}]}
    sm = tool.summarize(out)
    assert sm["calibration_status"] == "BLOCKED" and sm["dense_signal_available"] is False
    assert any("no dense signal" in r for r in sm["blocking_reasons"]) and any("positive cases" in r for r in sm["blocking_reasons"])
    assert sm["weak_rule_hypothesis"]["positives_in_weak_or_better"] == 1 and sm["weak_rule_hypothesis"]["ablations_in_weak_or_better"] == 0
