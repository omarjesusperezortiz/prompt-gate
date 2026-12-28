import json

import pytest

from prompt_gate import cli

SOURCE = {"file": "t.md", "text": "The default timeout is 5 seconds."}
BASE = {"facts": [["5"]], "critical": False, "sources": [SOURCE]}
CASES = [
    {**BASE, "id": "a", "question": "Default timeout?", "answerable": True, "ci": True},
    {**BASE, "id": "b", "question": "Capital of Peru?", "answerable": False, "ci": False},
]


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A small project where the fake model is good or bad depending on the prompt."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "cases.json").write_text(json.dumps(CASES))
    (tmp_path / "good.txt").write_text("good")
    (tmp_path / "bad.txt").write_text("bad")
    (tmp_path / "gate.toml").write_text(
        'model = "fake"\nprompt = "good.txt"\ncases = "cases.json"\n'
        "[max_drop]\nfacts = 5\ncitations = 5\nrefusals = 5\n"
    )

    def fake_model(name):
        def ask(system, user):
            assert "[1] The default timeout" in user
            if system == "bad" or "timeout?" in user:
                return "It is 5 seconds [1]."
            return "I don't know."

        return ask

    monkeypatch.setattr(cli, "ollama", fake_model)
    return tmp_path


def test_worse_prompt_fails_the_gate(project, capsys):
    assert cli.main(["run", "--out", "out/before.json"]) == 0
    assert cli.main(["run", "--out", "out/after.json", "--prompt", "bad.txt"]) == 0
    code = cli.main(["compare", "out/before.json", "out/after.json", "--report", "report.md"])
    assert code == 1
    report = (project / "report.md").read_text()
    assert "FAIL" in report
    assert "Capital of Peru?" in report


def test_same_prompt_passes(project):
    cli.main(["run", "--out", "a.json"])
    assert cli.main(["compare", "a.json", "a.json"]) == 0


def test_ci_flag_runs_only_the_marked_cases(project):
    cli.main(["run", "--out", "a.json", "--ci"])
    assert [r["id"] for r in json.loads((project / "a.json").read_text())["rows"]] == ["a"]
