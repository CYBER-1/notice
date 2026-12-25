"""Would the tests have noticed? python penman_2022.py path/to/pyet-1.2.2 (the source from PyPI, unpacked)

Plants mistakes in the Penman formula only, as it was in December 2022, before its correction was lost.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from notice.run import Project

FILE = "pyet/combination.py"
# These three fail in the release itself: two are given humidity as a fraction, one leaves a value out. None is about Penman.
BROKEN = ["test_haude", "test_romanenko", "test_linacre"]


def main():
    folder = Path(sys.argv[1]).resolve()
    starts = [n for n, line in enumerate((folder / FILE).read_text().splitlines(), 1) if line.startswith("def ")]
    penman = range(*next(pair for pair in zip(starts, starts[1:]) if _name(folder, pair[0]) == "penman"))
    project = Project(folder, "pyet", tests=sorted(str(p.relative_to(folder)) for p in folder.glob("tests/test*.py")),
                      options=[f"--deselect=tests/test_temperature.py::{name}" for name in BROKEN])
    result = project.check(100, choose=lambda possible, count, chance: [
        m for m in possible if m.path == FILE and m.line in penman])
    for outcome in result.outcomes:
        said = "noticed" if outcome.noticed else "wrong answer, tests passed" if outcome.change else "no answer changed"
        print(f"{said}: {outcome.mistake.before} became {outcome.mistake.after}")


def _name(folder, line):
    return (folder / FILE).read_text().splitlines()[line - 1][4:].split("(")[0]


if __name__ == "__main__":
    main()
