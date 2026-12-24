"""Runs the tests as they were before each fix on the program as it was after it.

    python old_tests.py path/to/pvlib-python [numbers of the cases to run]

A test that passed on the wrong program and fails on the corrected one had written the wrong answer down as
the right one. Mistakes planted near such a test are noticed, and the mistake that is already there is not.
"""

import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from run import HERE, failing, git


def reasons(folder, tests):
    """The first line of what each failing test says."""
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "--no-header", "--tb=line", "-p", "no:cacheprovider", *tests],
                          cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                          env={"PATH": "/usr/bin:/bin", "HOME": "/tmp", "PYTHONPATH": str(folder), "NUMBA_DISABLE_JIT": "1", "MPLBACKEND": "Agg",
                               "PYTHONDONTWRITEBYTECODE": "1"})
    return [line.replace(str(folder) + "/", "") for line in done.stdout.splitlines() if re.match(r"\S+\.py:\d+: ", line)]


def check(repository, case):
    with tempfile.TemporaryDirectory(prefix="after-") as place:
        folder = Path(place, "pvlib-python")
        git(repository, "worktree", "add", "--detach", "--force", str(folder), case["fix"] + "^")
        try:
            tests = "tests" if (folder / "tests").is_dir() else "pvlib/tests"
            before = failing(folder, [tests])
            changed = git(repository, "diff", "--name-only", f"{case['fix']}^", case["fix"]).split()
            program = [path for path in changed if path.startswith("pvlib/") and not path.startswith("pvlib/tests/")]
            git(folder, "checkout", case["fix"], "--", *program)
            after = [name for name in failing(folder, [tests]) if name not in before]
            why = reasons(folder, after) if after else []
        finally:
            git(repository, "worktree", "remove", "--force", str(folder))
    return {"number": case["number"], "error": case["error"], "fails_on_the_corrected_program": after, "why": why, "already_failing": len(before)}


def main():
    repository = Path(sys.argv[1]).resolve()
    asked = {int(number) for number in sys.argv[2:]}
    cases = [case for case in json.loads((HERE / "cases.json").read_text()) if not asked or case["number"] in asked]
    file = HERE / "results" / "old-tests.json"
    found = {str(x["number"]): x for x in json.loads(file.read_text())} if file.exists() else {}
    with ThreadPoolExecutor(2) as pool:
        for result in pool.map(lambda case: check(repository, case), cases):
            found[str(result["number"])] = result
            print(result["number"], len(result["fails_on_the_corrected_program"]), "of the old tests fail on the corrected program", flush=True)
            file.write_text(json.dumps(sorted(found.values(), key=lambda x: x["number"]), indent=1))


if __name__ == "__main__":
    main()
