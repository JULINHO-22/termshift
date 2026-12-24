"""Termshift. Exact scheduling for a fictional, eight-course field studies program.

Python 3.11+. All constraints and examples belong to the fictional catalog in
content/. This module has no network, storage or third-party dependencies.
"""

import argparse
import json
from collections import deque
from dataclasses import dataclass
from itertools import combinations


@dataclass(frozen=True)
class Course:
    credits: int
    window: str = "any"
    prior: tuple[str, ...] = ()
    together: tuple[str, ...] = ()


# TS-01 windows, TS-02 earlier passes, TS-03 same-term pairs, TS-04 credits.
CATALOG = {
    "FM": Course(3, "odd", together=("FL",)),
    "FL": Course(1, "odd", together=("FM",)),
    "ST": Course(2),
    "MP": Course(2),
    "WR": Course(2),
    "AN": Course(3, "even", prior=("FM", "FL", "ST")),
    "DS": Course(3, "odd", prior=("AN",)),
    "EX": Course(2, "even", prior=("DS", "MP", "WR")),
}
ALL = frozenset(CATALOG)
Plan = tuple[tuple[str, ...], ...]
SCENARIOS = {
    "baseline": (6, False),
    "deferred": (6, True),
    "cap4": (4, False),
    "both": (4, True),
    "cap3": (3, False),
}


def credits(courses):
    return sum(CATALOG[code].credits for code in courses)


def phase(term: int) -> str:
    return "odd" if term % 2 else "even"


def positive(value: int, name: str):
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def check_term(completed, courses, term: int, cap: int, defer_field: bool):
    """Check a proposed term. Empty terms are legal, and consume one semester."""
    positive(term, "term")
    positive(cap, "cap")
    now = frozenset(courses)
    if len(now) != len(courses):
        raise ValueError(f"T{term} TS-05 duplicate course")
    unknown = (now | completed) - ALL
    if unknown:
        raise ValueError(f"T{term} TS-05 unknown course {min(unknown)}")
    if now & completed:
        raise ValueError(f"T{term} TS-05 repeated course {min(now & completed)}")
    for code in sorted(now):
        rule = CATALOG[code]
        if rule.window not in ("any", phase(term)):
            raise ValueError(f"T{term} TS-01 {code} requires an {rule.window} term")
        if defer_field and term == 1 and code == "FM":
            raise ValueError("T1 TS-01 FM deferred")
        for other in rule.together:
            if other not in now:
                raise ValueError(f"T{term} TS-03 {code} requires {other} now")
        for other in rule.prior:
            if other not in completed:
                raise ValueError(f"T{term} TS-02 {code} requires {other} earlier")
    if credits(now) > cap:
        raise ValueError(f"T{term} TS-04 {credits(now)} credits exceed {cap}")


def validate(plan: Plan, cap: int = 6, defer_field: bool = False):
    """Replay a full graduation certificate. Raise ValueError on the first breach."""
    positive(cap, "cap")
    done = frozenset()
    for term, courses in enumerate(plan, 1):
        if done == ALL:
            raise ValueError(f"T{term} TS-05 term after graduation")
        check_term(done, courses, term, cap, defer_field)
        done = done.union(courses)
    if done != ALL:
        raise ValueError(f"TS-05 missing courses: {' '.join(sorted(ALL - done))}")


def solve(cap: int = 6, defer_field: bool = False) -> Plan | None:
    """Find a shortest plan without a time limit. None means no plan exists."""
    positive(cap, "cap")
    queue = deque([(frozenset(), ())])
    seen = set()
    while queue:
        done, plan = queue.popleft()
        if done == ALL:
            validate(plan, cap, defer_field)
            return plan
        t = len(plan) + 1
        # Marking T1 separately prevents pruning a needed wait until T3.
        state = (done, phase(t), defer_field and t == 1)
        if state in seen:
            continue
        seen.add(state)
        available = sorted(
            code for code in ALL - done
            if CATALOG[code].window in ("any", phase(t))
            and done.issuperset(CATALOG[code].prior)
            and not (defer_field and t == 1 and code == "FM")
        )
        # All subsets, including waiting. Sorting only breaks shortest-path ties.
        choices = []
        for size in range(len(available) + 1):
            for choice in combinations(available, size):
                if credits(choice) > cap:
                    continue
                if all(set(CATALOG[c].together).issubset(choice) for c in choice):
                    choices.append(choice)
        for choice in sorted(choices, key=lambda x: (-credits(x), x)):
            queue.append((done.union(choice), plan + (choice,)))
    return None


def report(cap: int, defer_field: bool) -> dict:
    plan = solve(cap, defer_field)
    return {
        "cap": cap,
        "defer_field": defer_field,
        "earliest_graduation": len(plan) if plan is not None else None,
        "feasible": plan is not None,
        "terms": [
            {"term": i, "courses": list(courses), "credits": credits(courses)}
            for i, courses in enumerate(plan or (), 1)
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print machine-readable results")
    parser.add_argument("--cap", type=int, help="run just one case, with this positive credit limit")
    parser.add_argument("--defer-field", action="store_true", help="run one case excluding FM in T1")
    parser.add_argument("--lang", choices=("en", "es"), default="en", help="plain text output")
    args = parser.parse_args()
    if args.cap is not None and args.cap < 1:
        parser.error("--cap must be a positive integer")
    cases = SCENARIOS
    if args.cap is not None or args.defer_field:
        cases = {"custom": (args.cap if args.cap is not None else 6, args.defer_field)}
    results = {name: report(*settings) for name, settings in cases.items()}
    if args.json:
        print(json.dumps(results, indent=2))
        return
    es = args.lang == "es"
    for name, case in results.items():
        limit = case["cap"]
        delay = case["defer_field"]
        header = (f"tope {limit}, FM aplazado" if delay else f"tope {limit}, sin aplazar")
        if not es:
            header = f"cap {limit}, " + ("FM deferred" if delay else "no deferral")
        print(f"{name} ({header})")
        if not case["feasible"]:
            print("  Sin plan viable (TS-03 + TS-04)" if es else "  Infeasible (TS-03 + TS-04)")
            continue
        idle = "espera" if es else "wait"
        for row in case["terms"]:
            codes = " ".join(row["courses"]) or idle
            print(f"  T{row['term']}  {codes:10} {row['credits']}/{limit}")
        label = "Egreso mínimo" if es else "Earliest graduation"
        print(f"  {label} T{case['earliest_graduation']}")


if __name__ == "__main__":
    main()
