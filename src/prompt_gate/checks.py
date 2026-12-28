"""Grade one answer. Plain code, so the same answer always gets the same grade."""

import re

CHECKS = {
    "facts": "Contains the expected facts",
    "citations": "Cites a source that exists",
    "refusals": 'Says "I don\'t know" when the sources have no answer',
}


def is_refusal(answer: str) -> bool:
    return answer.strip().lower().replace("\u2019", "'").startswith("i don't know")


def has_facts(answer: str, facts: list[list[str]]) -> bool:
    """Every group must appear; inside a group any spelling is fine."""
    answer = answer.lower()
    return all(any(option.lower() in answer for option in group) for group in facts)


def cites_a_source(answer: str, source_count: int) -> bool:
    """True for "[1]" in the text. `items[1]` inside code does not count."""
    prose = re.sub(r"```.*?(```|$)|`[^`\n]*`", "", answer, flags=re.DOTALL)
    numbers = re.findall(r"\d+", " ".join(re.findall(r"\[[\d,\s]+\]", prose)))
    return any(1 <= int(n) <= source_count for n in numbers)


def grade(case: dict, answer: str) -> dict[str, bool]:
    """Which checks apply depends on the case: some questions have no answer."""
    if not case["answerable"]:
        return {"refusals": is_refusal(answer)}
    return {
        "facts": not is_refusal(answer) and has_facts(answer, case["facts"]),
        "citations": cites_a_source(answer, len(case["sources"])),
    }
