"""Regression, independent enumeration and content parity tests. No network needed."""

import itertools
import json
import subprocess
import sys
import unittest
from pathlib import Path

import planner as p


HERE = Path(__file__).resolve().parent


def oracle(cap, defer_field):
    """Independent assignment of course dates, with graduation no later than T6.

    No planner functions or constants are used. The six-term cutoff follows
    from a constructive witness for cap >= 4. At smaller caps FM+FL never fit.
    """
    for final in (2, 4, 6):
        for design in range(1, final, 2):
            for analysis in range(2, design, 2):
                for field in range(3 if defer_field else 1, analysis, 2):
                    for stats, mapping, writing in itertools.product(
                        range(1, analysis), range(1, final), range(1, final)
                    ):
                        loads = [0] * (final + 1)
                        for when, units in (
                            (field, 4), (analysis, 3), (design, 3), (final, 2),
                            (stats, 2), (mapping, 2), (writing, 2),
                        ):
                            loads[when] += units
                        if max(loads) <= cap:
                            return final
    return None


class GraduationTests(unittest.TestCase):
    def test_independent_earliest_term(self):
        for cap, deferred in itertools.product(range(1, 20), (False, True)):
            with self.subTest(cap=cap, defer_field=deferred):
                plan = p.solve(cap, deferred)
                self.assertEqual(None if plan is None else len(plan), oracle(cap, deferred))
                if plan is not None:
                    p.validate(plan, cap, deferred)
                    self.assertEqual(sum(map(p.credits, plan)), 18)

    def test_annual_cycle_and_overlap(self):
        baseline = p.solve()
        deferred = p.solve(6, True)
        cap4 = p.solve(4)
        both = p.solve(4, True)
        self.assertEqual(tuple(map(len, (baseline, deferred, cap4, both))), (4, 6, 6, 6))
        self.assertEqual(deferred[1], ())
        self.assertEqual(deferred[2], ("FL", "FM"))
        self.assertEqual(both[-3:], (("AN",), ("DS",), ("EX",)))
        self.assertIsNone(p.solve(3))

    def test_deferred_plan_can_rearrange_an_idle_term(self):
        plan = (("MP", "ST"), ("WR",), ("FL", "FM"), ("AN",), ("DS",), ("EX",))
        p.validate(plan, 6, True)
        p.validate(plan, 4, True)

    def test_window_and_deferral_are_different_failures(self):
        with self.assertRaisesRegex(ValueError, "TS-01 FM deferred"):
            p.check_term(set(), ("FL", "FM"), 1, 6, True)
        with self.assertRaisesRegex(ValueError, "TS-01.*odd"):
            p.check_term(set(), ("FL", "FM"), 2, 6, False)
        p.check_term(set(), ("FL", "FM"), 3, 6, True)

    def test_simultaneous_statistics_does_not_unlock_analysis(self):
        with self.assertRaisesRegex(ValueError, "TS-02 AN requires ST earlier"):
            p.check_term({"FL", "FM"}, ("ST", "AN"), 2, 6, False)

    def test_both_directions_of_corequisite(self):
        for single in ("FL", "FM"):
            with self.assertRaisesRegex(ValueError, "TS-03"):
                p.check_term(set(), (single,), 1, 6, False)

    def test_cannot_bank_unused_credits(self):
        with self.assertRaisesRegex(ValueError, "TS-04"):
            p.validate(((), (), ("FL", "FM", "ST")), 5)

    def test_bad_certificates(self):
        for plan, message in (
            ((("ZZ",),), "unknown"),
            ((("ST", "ST"),), "duplicate"),
            ((("ST",), ("ST",)), "repeated"),
            ((), "missing"),
            (p.solve() + ((),), "after graduation"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                p.validate(plan)

    def test_positive_integer_limits(self):
        for value in (0, -1, 3.5, True):
            with self.assertRaises(ValueError):
                p.solve(value)

    def test_published_schedules_match_the_solver(self):
        body = (HERE / "content" / "graduation-proof.md").read_text(encoding="utf-8")
        for name in ("baseline", "deferred", "cap4", "both"):
            line, = [s for s in body.splitlines() if s.startswith(f"| {name} |")]
            fields = [s.strip() for s in line.split("|")[1:-1]]
            cap, deferred = p.SCENARIOS[name]
            self.assertEqual(int(fields[1]), cap)
            self.assertEqual(fields[2], "Yes / Sí" if deferred else "No")
            rendered = [" ".join(row) or "—" for row in p.solve(cap, deferred)]
            self.assertEqual(fields[3:], rendered + [""] * (6 - len(rendered)))

    def test_published_course_loads(self):
        body = (HERE / "content" / "credit-cap.md").read_text(encoding="utf-8")
        for code, course in p.CATALOG.items():
            line, = [s for s in body.splitlines() if s.startswith(f"| {code} |")]
            self.assertEqual(int(line.split("|")[-2]), course.credits)

    def test_json_contract(self):
        raw = subprocess.check_output([sys.executable, "-B", str(HERE / "planner.py"), "--json"])
        data = json.loads(raw)
        self.assertEqual({k: v["earliest_graduation"] for k, v in data.items()},
                         {"baseline": 4, "deferred": 6, "cap4": 6, "both": 6, "cap3": None})
        self.assertEqual(data["cap3"]["terms"], [])
        self.assertFalse(data["cap3"]["feasible"])
        self.assertEqual(data["deferred"]["terms"][1], {"term": 2, "courses": [], "credits": 0})


if __name__ == "__main__":
    unittest.main()
