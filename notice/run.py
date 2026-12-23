"""Plants mistakes one at a time and watches what the tests make of them."""

import math
import os
import pickle
import random
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from .mistakes import find

IGNORED = shutil.ignore_patterns(".git", ".tox", ".venv", "*.pyc", "__pycache__", ".pytest_cache")
# Smaller differences than this share of an answer are rounding, not mistakes.
ROUNDING = 1e-6


@dataclass(frozen=True)
class Change:
    """The answer that moved most: what a test was given before and after the mistake."""

    test: str  # or a fixture that several tests share
    function: str
    before: float
    after: float
    size: float  # the difference, as a share of the largest number in that answer


@dataclass(frozen=True)
class Outcome:
    mistake: object
    noticed: bool
    tests: int  # how many tests run the line
    change: Change | None = None  # only looked for when no test noticed

    @property
    def wrong_answer(self):
        """True when a test was handed a different answer and passed."""
        return not self.noticed and self.change is not None


@dataclass(frozen=True)
class Report:
    outcomes: list
    possible: int  # mistakes that could have been planted in lines the tests run
    unreached: list  # mistakes that could be made in lines no test runs
    tests: int

    def count(self, kind):
        return sum(1 for outcome in self.outcomes if getattr(outcome, kind))


class Project:
    """A research package and its tests. Everything happens in copies; the original is only read."""

    def __init__(self, folder, package, tests=(), python=sys.executable, options=(), thorough=True, only=None):
        self.folder, self.package = Path(folder).resolve(), package
        self.tests, self.python, self.options = list(tests), python, list(options)
        self.thorough = thorough
        self.only = only  # {path: lines} to look at, such as the lines a pull request changes

    def check(self, count=100, seed=0, workers=4, timeout=120, progress=None, choose=None):
        with tempfile.TemporaryDirectory(prefix="notice-") as folder:
            copies = [Path(folder, str(number)) for number in range(max(workers, 2))]
            for copy in copies:
                shutil.copytree(self.folder, copy, ignore=IGNORED)
                shutil.copy(Path(__file__).with_name("seen.py"), copy / "notice_seen.py")

            with ThreadPoolExecutor(len(copies)) as pool:
                reach = pool.submit(self._tests_by_line, copies[0])
                twice = [pool.submit(self._answers, copy) for copy in copies[:2]] if workers > 2 else None
                reach = reach.result()
                twice = [run.result() for run in twice] if twice else [self._answers(c) for c in copies[:2]]
            # Tests that use chance give new answers every time, so theirs cannot be compared.
            usual = {test: answers for test, answers in twice[0].items()
                     if _biggest_change({test: answers}, {test: twice[1].get(test)}) is None}

            possible, unreached = self._places(copies[0], reach)
            chosen = (choose or _spread)(possible, count, random.Random(seed))
            idle = copies[:]

            def attempt(mistake):
                copy = idle.pop()
                try:
                    outcome = self._plant(copy, mistake, sorted(reach[mistake.path, mistake.line]),
                                          usual, timeout)
                finally:
                    idle.append(copy)
                if progress:
                    progress(outcome)
                return outcome

            with ThreadPoolExecutor(workers) as pool:
                outcomes = list(pool.map(attempt, chosen))
            return Report(outcomes, len(possible), unreached, sum(" fixture" not in name for name in twice[0]))

    def _tests_by_line(self, copy):
        """Runs all tests once and notes which tests run which line."""
        data, seen = copy / "notice.coverage", copy / "notice.answers"
        done = self._pytest(copy, self.tests, None, "-p", "pytest_cov", f"--cov={self.package}",
                            "--cov-context=test", "--cov-report=", COVERAGE_FILE=str(data), NOTICE_SEEN=str(seen))
        _must_pass(done)
        names, sharing = pickle.loads(seen.read_bytes())
        together = {name: set() for name in names if not name.endswith(" fixture")}
        for tests in sharing.values():
            for test in tests:
                together.setdefault(test, set()).update(tests)
        return _read_coverage(data, copy, together)

    def _answers(self, copy):
        """Runs all tests once and keeps the numbers each one was given."""
        file = copy / "notice.answers"
        _must_pass(self._pytest(copy, self.tests, None, NOTICE_SEEN=str(file)))
        return pickle.loads(file.read_bytes())[0]

    def _places(self, copy, reach):
        possible, unreached = [], []
        for path in sorted({path for path, _ in reach}):
            name = Path(path)
            if name.name.startswith(("test", "conftest")) or "tests" in name.parts:
                continue
            for mistake in find((copy / path).read_text(encoding="utf-8"), path):
                if self.only is not None and mistake.line not in self.only.get(path, ()):
                    continue
                (possible if (path, mistake.line) in reach else unreached).append(mistake)
        return possible, unreached

    def _plant(self, copy, mistake, tests, usual, timeout):
        file, answers = copy / mistake.path, copy / "notice.answers"
        original = file.read_bytes()
        answers.unlink(missing_ok=True)
        file.write_bytes(original[:mistake.start] + mistake.after.encode() + original[mistake.end:])
        try:
            done = self._pytest(copy, tests, timeout, "-x", NOTICE_SEEN=str(answers))
            if done.returncode == 0 and self.thorough:
                # A test can use a result that another test left behind, so ask all of them.
                done = self._pytest(copy, self.tests, 5 * timeout, "-x")
        except subprocess.TimeoutExpired:
            return Outcome(mistake, True, len(tests))  # somebody would notice that
        finally:
            file.write_bytes(original)
        if done.returncode != 0:
            return Outcome(mistake, True, len(tests))
        given = pickle.loads(answers.read_bytes())[0]
        change = _biggest_change({test: usual[test] for test in given if test in usual}, given)
        if change:
            # Before saying so, run the same tests again without the mistake. Tests can share
            # stored results, and then the order they run in decides what each one is given.
            _must_pass(self._pytest(copy, tests, None, "-x", NOTICE_SEEN=str(answers)))
            same = pickle.loads(answers.read_bytes())[0]
            change = _biggest_change({test: same[test] for test in given if test in usual}, given)
        return Outcome(mistake, False, len(tests), change)

    def _pytest(self, copy, tests, timeout, *extra, **settings):
        # Names go in a file because a long list of tests does not fit on a command line.
        names = copy / "notice.tests"
        names.write_text("\n".join(tests), encoding="utf-8")
        return subprocess.run(
            [self.python, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider",
             "-p", "notice_seen", *self.options, *extra, *([f"@{names}"] if tests else [])],
            cwd=copy, timeout=timeout, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env={**os.environ, "NOTICE_PACKAGE": self._package_in(copy),
                 "PYTHONPATH": os.pathsep.join([str(copy), str(copy / "src")]),
                 "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "MPLBACKEND": "Agg",
                 # Code that Numba has compiled hides its lines, and may be an old copy.
                 "NUMBA_DISABLE_JIT": "1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1",
                 **settings})

    def _package_in(self, copy):
        for parent in (copy, copy / "src"):
            if (parent / self.package).is_dir():
                return os.path.realpath(parent / self.package) + os.sep
            if (parent / f"{self.package}.py").is_file():
                return os.path.realpath(parent / f"{self.package}.py")
        raise SystemExit(f"There is no package called {self.package} in {self.folder}.")


def _must_pass(done):
    if done.returncode != 0:
        raise SystemExit("The tests have to pass before mistakes are planted.\n\n"
                         + done.stdout.decode(errors="replace")[-3000:])


def changed_lines(folder, revision):
    """The lines of a project that differ from a git revision, as {path: {line, ...}}."""
    done = subprocess.run(["git", "-C", str(folder), "diff", "--unified=0", "--relative", revision, "--", "*.py"],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if done.returncode != 0:
        raise SystemExit(done.stderr.strip())
    lines, path = {}, None
    for row in done.stdout.splitlines():
        if row.startswith("+++ "):
            path = row[6:] if row.startswith("+++ b/") else None
        elif hunk := path and re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@", row):
            first, count = int(hunk[1]), int(hunk[2] or 1)
            lines.setdefault(path, set()).update(range(first, first + count))
    return lines


def _read_coverage(data, copy, together):
    """Returns {(path, line): {test, ...}} from the coverage database.

    together has every test, with the tests that share a fixture with it.
    """
    from coverage import CoverageData

    measured = CoverageData(basename=str(data))
    measured.read()
    reach, at_import = {}, set()
    for path in measured.measured_files():
        name = str(Path(path).resolve().relative_to(copy.resolve()))
        for line, contexts in measured.contexts_by_lineno(path).items():
            for context in contexts:
                test, _, phase = context.partition("|")
                if test:
                    # What one test sets up may be used by every test that shares its fixtures.
                    tests = {test} if phase == "run" else {test} | together.get(test, set())
                    reach.setdefault((name, line), set()).update(tests)
                else:
                    at_import.add((name, line))
    # A line that runs when the package is imported can change the answer of any test.
    for place in at_import:
        reach[place] = set(together)
    return reach


def _biggest_change(before, after):
    """Compares what the tests were given, and returns the answer that moved most."""
    biggest = None
    for test, old in before.items():
        for (function, was), (other, now) in zip(old, after.get(test) or []):
            if function != other:
                break  # the test took another path from here, so the rest cannot be compared
            change = _difference(test, function, was, now)
            if change and (biggest is None or change.size > biggest.size):
                biggest = change
    return biggest


def _difference(test, function, was, now):
    if len(was) != len(now):
        return Change(test, f"the length of {function}", float(len(was)), float(len(now)),
                      abs(len(was) - len(now)) / len(was))
    if was == now:
        return None
    scale = max((abs(n) for n in was if math.isfinite(n)), default=0.0)
    widest, place = 0.0, None
    for index, (a, b) in enumerate(zip(was, now)):
        if a == b or (math.isnan(a) and math.isnan(b)):
            continue
        gap = abs(a - b) if math.isfinite(a) and math.isfinite(b) else math.inf
        if gap > widest:
            widest, place = gap, index
    if place is None or widest <= ROUNDING * scale:
        return None
    return Change(test, function, was[place], now[place], widest / scale if scale else math.inf)


def _spread(possible, count, chance):
    """Takes mistakes of each kind in turn, so that one common kind does not fill the list."""
    kinds = {}
    for mistake in possible:
        kinds.setdefault(mistake.kind, []).append(mistake)
    for group in kinds.values():
        chance.shuffle(group)
    chosen = []
    while len(chosen) < count and any(kinds.values()):
        for kind in sorted(kinds):
            if kinds[kind] and len(chosen) < count:
                chosen.append(kinds[kind].pop())
    return chosen
