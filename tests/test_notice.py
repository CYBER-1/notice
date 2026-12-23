import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from notice.mistakes import find
from notice import page, report
from notice.run import Change, Project, changed_lines

CODE = '''import functools

import numpy as np


def spread(values):
    return np.std(values, ddof=1)


def distance(a, b):
    return np.sqrt((a - b) ** 2)


def height(length, angle):
    return length * np.sin(np.radians(angle))


def table(heights):
    return {"centimetres": heights, "metres": heights / 100}


def over(value, limit):
    return value > limit


def noise(low, high):
    return low + np.random.default_rng().random() * (high - low)


@functools.lru_cache
def slow(number):
    return 1.0 if number > 100 else 2.0


def total(number):
    return slow(number) + slow(number + 1)


def survey(points):
    return {"largest": max(points), "range": max(points) - min(points)}


def never_tested(x):
    return x - 1
'''
TESTS = '''import numpy as np
import pytest
from small import distance, height, noise, over, slow, spread, survey, table, total


def test_spread():
    assert spread([1.0, 2.0, 3.0]) > 0


def test_distance():
    assert distance(5.0, 2.0) == 3.0


def test_height():
    assert np.isclose(height(2.0, 30.0), 1.0)


def test_table():
    assert set(table(np.array([180.0]))) == {"centimetres", "metres"}


def test_over():
    assert over(3, 2) and not over(1, 2)


def test_noise():
    assert np.isfinite(noise(0.0, 5.0))


def test_slow():
    assert slow(3) == 2.0


def test_total():
    assert slow(3) + total(3) == 6.0


@pytest.fixture(scope="module")
def shared():
    return survey([4.0, 9.0])


def test_largest(shared):
    assert shared["largest"] == 9.0


def test_range(shared):
    assert shared["range"] RANGE
'''


def planted(line):
    source = "import numpy as np\n" + line + "\n"
    results = []
    for mistake in find(source, "x.py"):
        data = source.encode()
        results.append((data[:mistake.start] + mistake.after.encode() + data[mistake.end:]).decode()
                       .splitlines()[1])
    return results


class Mistakes(unittest.TestCase):
    def test_each_kind(self):
        for line, expected in {
            "y = np.std(x, ddof=1)": "y = np.std(x, ddof=0)",
            "y = np.var(x)": "y = np.var(x, ddof=1)",
            "y = np.sin(np.radians(t))": "y = np.sin(t)",
            "y = np.log(x)": "y = np.log10(x)",
            "y = a - b": "y = (b - a)",
            "y = a + b - c": "y = (c - (a + b))",
            "y = (a - b) / (c + d)": "y = ((a - b) * (c + d))",
            "y = np.sqrt(a + b)": "y = (a + b)",
            "y = -a": "y = a",
            "y = r ** 2": "y = r",
            "y = 0.5 * m": "y = m",
            "y = m / 2": "y = m",
            "y = a / b": "y = (a * b)",
            "y = np.sum(x, axis=0)": "y = np.sum(x, axis=1)",
            "y = a < b": "y = a <= b",
            "y = x[1:]": "y = x[:]",
            "y = x[:-1]": "y = x[:]",
            "for i in range(n): pass": "for i in range(n - 1): pass",
            "y = x.copy()": "y = x",
            "y = 0.14 * x": "y = 1.4 * x",
            "y = 17.27 + x": "y = 172.7 + x",
            "y = x > 1e-6": "y = x > 0.00001",
            "def f(x, k=0.05): pass": "def f(x, k=0.5): pass",
            "y = np.nanmean(x)": "y = np.mean(x)",
            "y = x * 1000": "y = (x / 1000)",
            "y = 3600 * (a + b)": "y = ((a + b) / 3600)",
            "y = 0.6 + 0.3 * x": "y = 0.6 - 0.3 * x",
            "y = np.maximum(x, 0)": "y = x",
            "y = max(0, a - b)": "y = (a - b)",
            "y = np.clip(x, -1, 1)": "y = x",
            "y = x.clip(lower=0)": "y = x",
            "y = np.abs(x)": "y = x",
        }.items():
            self.assertIn(expected, planted(line), line)

    def test_every_change_still_parses(self):
        for line in ("y = (a - b) * (c / d) ** 2", "y = 1 - np.exp(-x / 2)", "y = é - ü"):
            for changed in planted(line):
                compile(changed, "x", "exec")

    def test_skips_harmless_sign_changes(self):
        self.assertNotIn("y = (b - a) ** 2", planted("y = (a - b) ** 2"))
        self.assertNotIn("y = abs((b - a))", planted("y = abs(a - b)"))

    def test_leaves_sums_that_may_be_text_or_counting(self):
        self.assertEqual(planted("y = name + suffix"), [])
        self.assertEqual(planted("y = i + 1"), [])

    def test_a_table_of_numbers_is_one_place(self):
        self.assertEqual(len(planted(f"y = {[[0.5, -1.5], [2.5, 3.5]]}")), 4)
        self.assertEqual(len(planted(f"y = np.array({[[0.5, -1.5, 2.5]] * 20})")), 1)

    def test_leaves_text_and_types_alone(self):
        self.assertEqual(planted("y = '%s' % x"), [])
        self.assertEqual(planted("def f(x: 'a' = None) -> dict[1:]: pass"), [])


class Runs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "small.py").write_text(CODE)
            Path(folder, "test_small.py").write_text(TESTS.replace("RANGE", "== 5.0"))
            cls.report = Project(folder, "small").check(count=50, workers=4)
            cls.code_after = Path(folder, "small.py").read_text()
        cls.outcome = {o.mistake.before: o for o in cls.report.outcomes}

    def test_leaves_the_code_as_it_was(self):
        self.assertEqual(self.code_after, CODE)

    def test_plants_every_mistake_in_lines_that_tests_run(self):
        self.assertEqual((self.report.possible, len(self.report.unreached)), (len(self.report.outcomes), 1))

    def test_notices_when_a_test_knows_the_answer(self):
        self.assertTrue(self.outcome["np.radians(angle)"].noticed)

    def test_shows_the_wrong_answer_that_a_test_accepted(self):
        outcome = self.outcome["1"]  # ddof=1, and the test only asks for a spread above zero
        self.assertTrue(outcome.wrong_answer)
        self.assertEqual((outcome.change.test, outcome.change.function), ("test_small.py::test_spread", "spread"))
        self.assertAlmostEqual(outcome.change.before, 1.0)
        self.assertAlmostEqual(outcome.change.after, (2 / 3) ** 0.5)

    def test_shows_which_column_of_a_table_changed(self):
        change = self.outcome["heights / 100"].change
        self.assertEqual((change.function, change.before, change.after), ("table (metres)", 1.8, 18000.0))
        self.assertAlmostEqual(change.size, 9999.0)

    def test_says_when_no_answer_changed(self):
        outcome = self.outcome["value > limit"]  # no test puts a value exactly at the limit
        self.assertEqual((outcome.noticed, outcome.change), (False, None))

    def test_ignores_answers_that_depend_on_chance(self):
        outcome = self.outcome["high - low"]
        self.assertEqual((outcome.noticed, outcome.change), (False, None))

    def test_ignores_answers_that_depend_on_stored_results(self):
        """Another test normally fills the store first, and then only the total is returned to this one."""
        self.assertIsNone(self.outcome["number > 100"].change)

    def test_runs_every_test_that_shares_a_fixture(self):
        """The fixture runs before test_largest, but it is test_range that notices."""
        outcome = self.outcome["max(points) - min(points)"]
        self.assertEqual((outcome.noticed, outcome.tests), (True, 2))

    def test_shows_a_wrong_answer_given_through_a_fixture(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "small.py").write_text(CODE)
            Path(folder, "test_small.py").write_text(TESTS.replace("RANGE", "is not None"))
            weak = Project(folder, "small").check(count=50, workers=4)
        change = {o.mistake.before: o for o in weak.outcomes}["max(points) - min(points)"].change
        self.assertEqual((change.function, change.before, change.after), ("survey (range)", 5.0, -5.0))
        self.assertIn("The tests that share shared passed.", report._effect(change))

    def test_report_and_page(self):
        def line_of(mistake):
            return CODE.splitlines()[mistake.line - 1].strip()

        text = report.text(self.report, line_of)
        self.assertIn("spread gave 0.8165, not 1. test_spread passed.", text)
        self.assertIn("A test that checks this number to within 10% would notice.", text)
        self.assertIn(f"small.py: {CODE.splitlines().index('    return x - 1') + 1}", text)
        html = page.write("small", self.report, line_of)
        self.assertIn("ddof=<del>1</del> <ins>0</ins>", html)
        self.assertIn("spread gave 0.8165, not 1.", html)


class PullRequest(unittest.TestCase):
    def test_plants_mistakes_only_in_lines_that_changed(self):
        """The project also has a src folder and asks for branch coverage, as many do."""
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "src").mkdir()
            Path(folder, "src", "small.py").write_text(CODE)
            Path(folder, "test_small.py").write_text(TESTS.replace("RANGE", "== 5.0"))
            Path(folder, "pyproject.toml").write_text("[tool.coverage.run]\nbranch = true\n")
            for command in (["init", "-q"], ["add", "."],
                            ["-c", "user.name=a", "-c", "user.email=a@b", "commit", "-q", "-m", "first"]):
                subprocess.run(["git", "-C", folder, *command], check=True)
            Path(folder, "src", "small.py").write_text(CODE.replace("length * np.sin", "1.0 * length * np.sin"))
            changed = changed_lines(folder, "HEAD")
            result = Project(folder, "small", only=changed).check(count=50, workers=4)
        line = next(n for n, text in enumerate(CODE.splitlines(), 1) if "np.radians" in text)
        self.assertEqual(changed, {"src/small.py": {line}})
        self.assertEqual({o.mistake.line for o in result.outcomes}, {line})
        self.assertTrue(result.outcomes and all(o.noticed for o in result.outcomes))
        self.assertEqual(result.unreached, [])


class Advice(unittest.TestCase):
    def test_tolerance_is_smaller_than_the_change(self):
        for size, said in ((float("inf"), "10%"), (0.1, "10%"), (0.05, "1%"), (0.0004, "0.01%")):
            self.assertIn(f"within {said} would", report._advice(Change("t", "f", 1.0, 2.0, size)))


if __name__ == "__main__":
    unittest.main()
