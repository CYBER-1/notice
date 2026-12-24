"""python -m notice path/to/project package_name

To see which expected answers name a source, use python -m notice.sources path/to/project
"""

import argparse
import sys
from pathlib import Path

from . import page, report
from .run import Project, changed_lines


def main():
    parser = argparse.ArgumentParser(
        prog="notice", description="Puts realistic mistakes into research code to see whether its tests notice.")
    parser.add_argument("folder", type=Path, help="the project's folder")
    parser.add_argument("package", help="the name you import, such as pyet")
    parser.add_argument("--tests", nargs="*", default=[], help="test files or folders, if not all of them")
    parser.add_argument("--python", default=sys.executable, help="the Python that has the project's packages")
    parser.add_argument("--count", type=int, default=100, help="how many mistakes to try")
    parser.add_argument("--changed", metavar="REVISION",
                        help="only the lines that differ from this git revision, such as main")
    parser.add_argument("--seed", type=int, default=0, help="the same number picks the same mistakes")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=120, help="seconds before a run counts as noticed")
    parser.add_argument("--quick", action="store_true",
                        help="only ask the tests that reach the line; the rest are asked too without this")
    parser.add_argument("--page", type=Path, help="also write the result as a web page")
    parser.add_argument("--json", type=Path, help="also write the result as data")
    parser.add_argument("--pytest", nargs="*", default=[], help="more options for pytest")
    options = parser.parse_args()

    def progress(outcome):
        mark = "." if outcome.noticed else "!" if outcome.wrong_answer else "-"
        print(mark, end="", file=sys.stderr, flush=True)

    project = Project(options.folder, options.package, options.tests, options.python, options.pytest,
                      not options.quick, changed_lines(options.folder, options.changed) if options.changed else None)
    result = project.check(options.count, options.seed, options.workers, options.timeout, progress)
    print(file=sys.stderr)

    def line_of(mistake):
        text = (project.folder / mistake.path).read_text(encoding="utf-8")
        return text.splitlines()[mistake.line - 1].strip()

    print(report.text(result, line_of))
    if options.page:
        options.page.write_text(page.write(options.package, result, line_of), encoding="utf-8")
    if options.json:
        options.json.write_text(report.as_json(result), encoding="utf-8")


if __name__ == "__main__":
    main()
