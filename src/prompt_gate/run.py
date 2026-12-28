"""Ask the model every question and grade the answers."""

import hashlib
import json
import time
import urllib.request
from collections.abc import Callable

from prompt_gate.checks import grade

OLLAMA = "http://localhost:11434"

# Gets the system prompt and the user message, returns the answer.
Model = Callable[[str, str], str]


def fingerprint(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:12]


def user_message(case: dict) -> str:
    sources = "\n\n".join(f"[{i}] {s['text']}" for i, s in enumerate(case["sources"], start=1))
    return f"Sources:\n\n{sources}\n\nQuestion: {case['question']}"


def run_cases(cases: list[dict], prompt: str, model_name: str, ask: Model, log=print) -> dict:
    rows = []
    for number, case in enumerate(cases, start=1):
        started = time.perf_counter()
        answer = ask(prompt, user_message(case))
        checks = grade(case, answer)
        rows.append(
            {
                "id": case["id"],
                "question": case["question"],
                "critical": case["critical"],
                "checks": checks,
                "seconds": round(time.perf_counter() - started, 2),
                "answer": answer,
            }
        )
        failed = [name for name, passed in checks.items() if not passed]
        log(
            f"{number}/{len(cases)} {'fail ' + ', '.join(failed) if failed else 'ok'}: "
            f"{case['question']}"
        )
    return {
        "model": model_name,
        "prompt": prompt,
        "cases": fingerprint(cases),  # two runs can only be compared on the same cases
        "rows": rows,
    }


def ollama(model_name: str) -> Model:
    def ask(system: str, user: str) -> str:
        body = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
            # As repeatable as possible: no randomness, fixed seed, and a cap on runaway answers.
            "options": {"temperature": 0, "seed": 1, "num_ctx": 4096, "num_predict": 400},
        }
        request = urllib.request.Request(
            f"{OLLAMA}/api/chat",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=600) as response:
            return json.load(response)["message"]["content"]

    return ask
