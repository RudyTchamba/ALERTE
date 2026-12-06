from app.agents import envelope as env


def test_search_without_query_uses_rationale():
    act, err = env.parse_envelope('{"action": "search_kb", "rationale": "Mesures de protection civile en cas de crue"}')
    assert err is None and act.query == "Mesures de protection civile en cas de crue"


def test_search_query_kept_when_present():
    act, err = env.parse_envelope('{"action": "search_kb", "query": "décret 98/031", "rationale": "autre chose"}')
    assert err is None and act.query == "décret 98/031"


def test_search_without_query_nor_rationale_still_rejected():
    act, err = env.parse_envelope('{"action": "search_kb"}')
    assert act is None and "query" in err


def test_alias_query_wins_over_rationale():
    act, err = env.parse_envelope('{"action": "search_kb", "q": "loi 86/016", "rationale": "je cherche la loi"}')
    assert err is None and act.query == "loi 86/016"
    act, err = env.parse_envelope('{"action": "search_kb", "args": {"query": "décret 98/031"}, "rationale": "autre"}')
    assert err is None and act.query == "décret 98/031"


def test_rationale_too_short_is_not_a_query():
    act, err = env.parse_envelope('{"action": "search_kb", "rationale": "crue"}')
    assert act is None and "query" in err
