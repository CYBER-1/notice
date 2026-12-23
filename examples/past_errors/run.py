"""python run.py path/to/pvlib-python [numbers of the cases to run]"""

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))

from notice import report
from notice.run import Project

ELSEWHERE = 20


def git(folder, *command):
    return subprocess.run(["git", "-C", str(folder), *command], check=True, stdout=subprocess.PIPE, text=True).stdout


def wrong_lines(repository, fix):
    """The lines of the package that the fix changed or removed, as {path: {line, ...}}."""
    lines, path = {}, None
    for row in git(repository, "show", "--format=", "--unified=0", fix, "--", "pvlib/*.py", ":!pvlib/tests").splitlines():
        if row.startswith("--- a/"):
            path = row[6:]
        elif hunk := re.match(r"@@ -(\d+)(?:,(\d+))? ", row):
            first, count = int(hunk[1]), int(hunk[2] or 1)
            lines.setdefault(path, set()).update(range(first, first + count))
    return {path: found for path, found in lines.items() if found}


def failing(folder, tests):
    """Tests that already fail, because the packages they use have moved on since."""
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "--no-header", "--tb=no", "-rfE", "-p", "no:cacheprovider", *tests],
                          cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                          env={"PATH": "/usr/bin:/bin", "HOME": "/tmp", "PYTHONPATH": str(folder), "NUMBA_DISABLE_JIT": "1", "MPLBACKEND": "Agg",
                               "PYTHONDONTWRITEBYTECODE": "1"})
    return sorted(set(re.findall(r"^(?:FAILED|ERROR) (\S+)", done.stdout, re.M)))


def main():
    repository = Path(sys.argv[1]).resolve()
    asked = {int(number) for number in sys.argv[2:]}
    for case in json.loads((HERE / "cases.json").read_text()):
        if asked and case["number"] not in asked:
            continue
        wrong = wrong_lines(repository, case["fix"])
        with tempfile.TemporaryDirectory(prefix="before-") as place:
            folder = Path(place, "pvlib-python")
            git(repository, "worktree", "add", "--detach", "--force", str(folder), case["fix"] + "^")
            try:
                tests = ["tests"] if (folder / "tests").is_dir() else ["pvlib/tests"]
                broken = failing(folder, tests)

                def choose(possible, count, chance):
                    inside = [m for m in possible if m.line in wrong.get(m.path, ())]
                    outside = [m for m in possible if m.path in wrong and m.line not in wrong[m.path]]
                    return inside + chance.sample(outside, min(count, len(outside)))

                project = Project(folder, "pvlib", tests, options=[f"--deselect={name}" for name in broken], thorough=False)
                found = project.check(count=ELSEWHERE, seed=case["number"], workers=2, timeout=900, choose=choose)
            finally:
                git(repository, "worktree", "remove", "--force", str(folder))
        data = json.loads(report.as_json(found))
        data["unreached"] = [m for m in data["unreached"] if m["path"] in wrong]
        data |= {**case, "wrong_lines": {path: sorted(lines) for path, lines in wrong.items()}, "already_failing": broken}
        (HERE / "results").mkdir(exist_ok=True)
        (HERE / "results" / f"{case['number']}.json").write_text(json.dumps(data, indent=1))
        inside = [o for o in found.outcomes if o.mistake.line in wrong.get(o.mistake.path, ())]
        others = [o for o in found.outcomes if o not in inside]
        unrun = [m for m in found.unreached if m.line in wrong.get(m.path, ())]
        print(case["number"], "wrong lines:", len(inside), "planted,", sum(o.noticed for o in inside), "noticed,", len(unrun), "never run;",
              "elsewhere:", len(others), "planted,", sum(o.noticed for o in others), "noticed", flush=True)


if __name__ == "__main__":
    main()
