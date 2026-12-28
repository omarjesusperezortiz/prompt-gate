import pytest

from prompt_gate.compare import compare

LIMITS = {"facts": 5, "citations": 5, "refusals": 5}


def make_run(passed: list[bool], check="facts", critical=(), cases="same"):
    rows = [
        {
            "id": str(i),
            "question": f"Q{i}",
            "critical": i in critical,
            "checks": {check: ok},
            "seconds": 1,
            "answer": "A",
        }
        for i, ok in enumerate(passed)
    ]
    return {"model": "m", "prompt": "p", "cases": cases, "rows": rows}


def test_same_results_pass():
    run = make_run([True, False])
    assert compare(run, run, LIMITS).passed


def test_small_drop_passes_and_is_still_listed():
    verdict = compare(make_run([True] * 40), make_run([False] + [True] * 39), LIMITS)
    assert verdict.passed
    assert verdict.checks[0].broken == ["0"]


def test_drop_over_the_limit_fails():
    verdict = compare(make_run([True] * 10), make_run([False] + [True] * 9), LIMITS)
    assert not verdict.passed
    assert "fell 10 points" in verdict.reasons[0]


def test_drop_equal_to_the_limit_passes():
    assert compare(make_run([True] * 20), make_run([False] + [True] * 19), LIMITS).passed


def test_critical_case_fails_even_when_the_total_is_the_same():
    before, after = make_run([True, False], critical=[0]), make_run([False, True], critical=[0])
    verdict = compare(before, after, LIMITS)
    assert verdict.checks[0].change == 0
    assert verdict.reasons == ['critical case broken: "Q0" (facts)']


def test_improvement_passes():
    verdict = compare(make_run([False] * 5), make_run([True] * 5), LIMITS)
    assert verdict.passed
    assert len(verdict.checks[0].fixed) == 5


def test_different_cases_cannot_be_compared():
    with pytest.raises(ValueError, match="different cases"):
        compare(make_run([True]), make_run([True], cases="other"), LIMITS)


@pytest.mark.parametrize(
    ("broken", "fixed", "expected"), [(1, 0, 1.0), (5, 0, 0.0625), (6, 0, 0.03125), (3, 3, 1.0)]
)
def test_chance_is_a_two_sided_sign_test(broken, fixed, expected):
    before = make_run([True] * broken + [False] * fixed)
    after = make_run([False] * broken + [True] * fixed)
    assert compare(before, after, LIMITS).checks[0].chance == pytest.approx(expected)
