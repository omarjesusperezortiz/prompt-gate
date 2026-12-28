import json
from pathlib import Path

from prompt_gate.checks import cites_a_source, grade, has_facts, is_refusal

CASE = {"answerable": True, "facts": [["5", "five"]], "sources": [{}, {}]}


def test_facts_need_every_group_in_any_spelling():
    assert has_facts("Five seconds to connect", [["5", "five"], ["connect"]])
    assert not has_facts("Five seconds", [["5", "five"], ["connect"]])


def test_citation_must_point_to_a_real_source():
    assert cites_a_source("Five [2].", 2)
    assert cites_a_source("Five [1, 9].", 2)
    assert not cites_a_source("Five [3].", 2)


def test_code_is_not_a_citation():
    assert not cites_a_source("Use `a[1]`.\n```\nb[1]\n```", 2)
    assert not cites_a_source("```\nunfinished[1]", 2)


def test_refusal_with_either_apostrophe():
    assert is_refusal("I don't know.")
    assert is_refusal("I don\u2019t know.")
    assert not is_refusal("Lima. I don't know more.")


def test_refusing_an_answerable_question_fails_even_if_it_mentions_the_fact():
    assert grade(CASE, "I don't know if it is five [1].") == {"facts": False, "citations": True}


def test_unanswerable_case_only_checks_the_refusal():
    case = {**CASE, "answerable": False}
    assert grade(case, "Lima [1].") == {"refusals": False}


def test_every_expected_fact_is_in_the_sources():
    """If not, the case asks the model to invent, and then calls the invention correct."""
    cases = json.loads((Path(__file__).parent.parent / "cases/httpx.json").read_text())
    for case in cases:
        sources = " ".join(source["text"] for source in case["sources"])
        assert has_facts(sources, case["facts"]), case["id"]
