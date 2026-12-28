"""Write the verdict as markdown, for a pull request comment."""

import statistics

from prompt_gate.checks import CHECKS
from prompt_gate.compare import CheckResult, Verdict


def quote(answer: str, limit: int = 300) -> str:
    text = " ".join(answer.split())
    text = text if len(text) <= limit else text[:limit] + "…"
    return text.replace("<", "&lt;")


def describe_luck(check: CheckResult) -> str:
    if not check.broken and not check.fixed:
        return "no case changed"
    return "unlikely to be luck" if check.chance < 0.05 else "could be luck"


def render(before: dict, after: dict, verdict: Verdict) -> str:
    lines = [f"## Prompt gate: {'PASS ✅' if verdict.passed else 'FAIL ❌'}", ""]
    lines += [f"- {reason}" for reason in verdict.reasons]
    if verdict.reasons:
        lines.append("")
    if before["model"] != after["model"]:
        lines += [f"Model: `{before['model']}` → `{after['model']}`", ""]
    if before["prompt"] != after["prompt"]:
        lines += ["The prompt changed.", ""]

    lines += ["| Check | Before | After | Broken | Fixed | |", "|---|---|---|---|---|---|"]
    for c in verdict.checks:
        lines.append(
            f"| {CHECKS[c.name]} | {c.before}/{c.total} | {c.after}/{c.total} "
            f"| {len(c.broken)} | {len(c.fixed)} | {describe_luck(c)} |"
        )
    speed = [statistics.median(row["seconds"] for row in run["rows"]) for run in (before, after)]
    lines += ["", f"Median time per answer: {speed[0]:.1f} s → {speed[1]:.1f} s", ""]

    old = {row["id"]: row for row in before["rows"]}
    new = {row["id"]: row for row in after["rows"]}
    broken: dict[str, list[str]] = {}
    for c in verdict.checks:
        for id in c.broken:
            broken.setdefault(id, []).append(c.name)
    if broken:
        lines += [f"<details><summary>Broken cases ({len(broken)})</summary>", ""]
        for id, names in broken.items():
            lines += [
                f"**{new[id]['question']}** ({', '.join(names)})",
                f"- Before: {quote(old[id]['answer'])}",
                f"- After: {quote(new[id]['answer'])}",
                "",
            ]
        lines.append("</details>")
    return "\n".join(lines).rstrip() + "\n"
