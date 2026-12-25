"""Break it yourself: python penman_today.py path/to/pyet-1.5.0 path/to/etmgeg_260.txt

Puts pyet's Penman formula right in a copy of release 1.5.0 (the source from PyPI, unpacked), then makes every mistake
Notice knows for that formula, one at a time. For each it prints a year's evaporation at De Bilt, the tests of pyet that
fail, and the tests worked out by hand that fail. Run it with the Python that runs pyet's tests.

The weather file comes with pyet's repository, in docs/examples/data/example_3.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from notice.mistakes import find  # noqa: E402

FILE, HAND = "pyet/combination.py", "test_against_published.py"
# Three formulas of 1.5.0 differ from the published equations. The tests worked out by hand only pass when all are put right.
CORRECTIONS = {
    FILE: [
        ("    aw=1,\n    bw=0.537,\n", "    aw=2.626,\n    bw=1.381,\n"),
        ("    w = wind * (\n        0.4\n        + 0.14 * exp(", "    w = 6.43 * (\n        0.4\n        + 1.4 * exp("),
        ("(0.605 + 0.345 * exp((j - 243) / 80) ** 2)\n", "(0.605 + 0.345 * exp(-(((j - 243) / 80) ** 2))) * wind\n"),
    ],
    "pyet/radiation.py": [
        ("rh, pressure=None, elevation=None, albedo=0.23, clip_zero=True\n):\n    \"\"\"Potential evapotranspiration calculated according to\n    :cite:t:`jensen",
         "rh, pressure=None, elevation=None, albedo=0, clip_zero=True\n):\n    \"\"\"Potential evapotranspiration calculated according to\n    :cite:t:`jensen"),
        ("- 0.0011 * wind\n", "- 0.0011 * wind**2\n"),
    ],
}
SUM = """
import sys, warnings
warnings.filterwarnings("ignore")
import pandas as pd, pyet
day = pd.read_csv(sys.argv[1], skiprows=46, skipinitialspace=True, index_col="YYYYMMDD", parse_dates=True).loc["2018"]
total = pyet.penman(day.TG / 10, day.FG / 10, rs=day.Q / 100, elevation=4, lat=0.91,
                    tmax=day.TX / 10, tmin=day.TN / 10, rh=day.UG).sum()
print(float(total))
"""


def main():
    release, weather = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    with tempfile.TemporaryDirectory() as folder:
        right = Path(folder) / "right"
        shutil.copytree(release, right)
        for path, changes in CORRECTIONS.items():
            text = (right / path).read_text()
            for wrong, corrected in changes:
                assert text.count(wrong) == 1, f"{path} is not the one of release 1.5.0"
                text = text.replace(wrong, corrected)
            (right / path).write_text(text)
        shutil.copy(HERE / HAND, right / "tests" / HAND)

        code = (right / FILE).read_text()
        planted = [m for m in find(code, FILE) if m.line in _lines_of(code, "penman")]
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda mistake: _run(right, weather, code, mistake), [None, *planted]))
    for mistake, (year, own, hand) in zip([None, *planted], results):
        said = f"{mistake.before} became {mistake.after}" if mistake else "As it should be"
        print(f"{said}: {year:,.0f} mm. pyet's own tests that fail: {', '.join(own) or 'none'}. By hand: {', '.join(hand) or 'none'}.")


def _lines_of(code, name):
    starts = [n for n, line in enumerate(code.splitlines(), 1) if line.startswith("def ")]
    first = next(n for n in starts if code.splitlines()[n - 1].startswith(f"def {name}("))
    return range(first, next(n for n in starts if n > first))


def _run(right, weather, code, mistake):
    """A year's evaporation with one mistake, and which tests fail."""
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / "pyet"
        shutil.copytree(right, copy)
        if mistake:
            raw = code.encode()  # places are counted in bytes
            (copy / FILE).write_bytes(raw[:mistake.start] + mistake.after.encode() + raw[mistake.end:])
        environment = {**os.environ, "PYTHONPATH": str(copy)}
        year = subprocess.run([sys.executable, "-c", SUM, str(weather)], env=environment, check=True, stdout=subprocess.PIPE, text=True)
        tests = sorted(str(path) for path in copy.glob("tests/test*.py"))
        subprocess.run([sys.executable, "-m", "pytest", "-q", "--junitxml=out.xml", *tests], cwd=copy, env=environment, stdout=subprocess.DEVNULL)
        failed = [case for case in ElementTree.parse(copy / "out.xml").iter("testcase") if case.find("failure") is not None or case.find("error") is not None]
    names = {hand: sorted(c.get("name") for c in failed if (Path(HAND).stem in c.get("classname")) == hand) for hand in (False, True)}
    return float(year.stdout), names[False], names[True]


if __name__ == "__main__":
    main()
