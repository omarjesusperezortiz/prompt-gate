"""Compare two runs, case by case, and decide PASS or FAIL."""

from dataclasses import dataclass, field
from math import comb

from prompt_gate.checks import CHECKS


@dataclass
class CheckResult:
    name: str
    total: int
    before: int  # how many cases passed
    after: int
    broken: list[str]  # ids that passed before and fail now
    fixed: list[str]

    @property
    def change(self) -> float:
        """In percentage points."""
        return 100 * (self.after - self.before) / self.total

    @property
    def chance(self) -> float:
        """How often luck alone would give a result at least this uneven (sign test).

        If the change did nothing, a case that flips is as likely to break as to be fixed,
        like a coin. 5 broken and 0 fixed is 5 heads in a row.
        """
        flips = len(self.broken) + len(self.fixed)
        most = max(len(self.broken), len(self.fixed))
        tail = sum(comb(flips, k) for k in range(most, flips + 1)) / 2**flips
        return min(1.0, 2 * tail)


@dataclass
class Verdict:
    checks: list[CheckResult]
    reasons: list[str] = field(default_factory=list)  # empty means PASS

    @property
    def passed(self) -> bool:
        return not self.reasons


def compare(before: dict, after: dict, max_drop: dict[str, float]) -> Verdict:
    if before["cases"] != after["cases"]:
        raise ValueError("These runs used different cases, so their scores cannot be compared.")
    old = {row["id"]: row for row in before["rows"]}
    new = {row["id"]: row for row in after["rows"]}
    verdict = Verdict([])

    for name in CHECKS:
        ids = [id for id, row in old.items() if name in row["checks"]]
        if not ids:
            continue
        result = CheckResult(
            name=name,
            total=len(ids),
            before=sum(old[id]["checks"][name] for id in ids),
            after=sum(new[id]["checks"][name] for id in ids),
            broken=[i for i in ids if old[i]["checks"][name] and not new[i]["checks"][name]],
            fixed=[i for i in ids if new[i]["checks"][name] and not old[i]["checks"][name]],
        )
        verdict.checks.append(result)

        if -result.change > max_drop[name]:
            verdict.reasons.append(
                f"`{name}` fell {-result.change:.0f} points (the limit is {max_drop[name]:g})"
            )
        for id in result.broken:
            if new[id]["critical"]:
                verdict.reasons.append(f'critical case broken: "{new[id]["question"]}" ({name})')
    return verdict
