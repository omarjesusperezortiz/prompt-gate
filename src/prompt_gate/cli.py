"""Command line: `prompt-gate run` and `prompt-gate compare`."""

import argparse
import json
import sys
import tomllib
from pathlib import Path

from prompt_gate.compare import compare
from prompt_gate.report import render
from prompt_gate.run import ollama, run_cases


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="prompt-gate", description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("gate.toml"))
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="ask every question and save the graded answers")
    run.add_argument("--out", type=Path, required=True)
    run.add_argument("--prompt", type=Path, help="use this prompt instead of the one in the config")
    run.add_argument("--model", help="use this model instead of the one in the config")
    run.add_argument("--ci", action="store_true", help="only the cases marked for CI")

    comp = commands.add_parser("compare", help="exit code 0 is PASS, 1 is FAIL")
    comp.add_argument("before", type=Path)
    comp.add_argument("after", type=Path)
    comp.add_argument("--report", type=Path, help="also save the report as markdown")

    args = parser.parse_args(argv)
    config = tomllib.loads(args.config.read_text())

    if args.command == "run":
        cases = json.loads(Path(config["cases"]).read_text())
        if args.ci:
            cases = [case for case in cases if case["ci"]]
        model = args.model or config["model"]
        prompt = (args.prompt or Path(config["prompt"])).read_text()
        result = run_cases(cases, prompt, model, ollama(model))
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
        return 0

    before, after = (json.loads(path.read_text()) for path in (args.before, args.after))
    verdict = compare(before, after, config["max_drop"])
    report = render(before, after, verdict)
    print(report)
    if args.report:
        args.report.write_text(report)
    return 0 if verdict.passed else 1


if __name__ == "__main__":
    sys.exit(main())
