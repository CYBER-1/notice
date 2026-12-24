"""python -m notice.sources path/to/project

A test that was written by copying what the program printed will agree with the program even when
both are wrong. This lists the calculated numbers written into the tests as the right answers, and
says which of them name a source: a paper, a table, another program, a sum done by hand. It only
reads the files. It runs nothing, and it does not see answers that a test loads from a data file.

Any hint of where a number came from counts, in the test, just above it, or at the top of the file.
"""

import argparse
import ast
import io
import json
import re
import tokenize
from dataclasses import asdict, dataclass
from pathlib import Path

EXPECTED = re.compile(r"expect|truth|true_|target|desired|correct|known|reference|\bexp\b|_exp\b|^exp_|answer", re.I)
MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
SOURCE = re.compile(
    r"https?://|\bdoi\b|\btables?\b|\beqs?\b|\bequations?\b|\bfig(ure)?s?\b|\bet al\b|\bpages?\b|\bpp?\. ?\d"
    r"|\((1[89]|20)\d\d[a-z]?\)|(?-i:\b(?!" + MONTHS + r")[A-Z][a-z]+,? (1[89]|20)\d\d[a-z]?\b(?!-))"
    r"|\bmatlab\b|\bspreadsheet\b|\bexcel\b|\bfortran\b|\bcalculator\b|\bin r\b|\br package\b|\bsas\b|\bspss\b"
    r"|\bhand\b|\bmanual(ly)?\b|\banalytic(al|ally)?\b|\bhandbook\b|\btextbook\b|\bchapter\b|\bpublished\b|\bpapers?\b"
    r"|\b(astm|iec|ieee|asce|ansi|nist)\b|\biso (?!8601)\d"
    r"|\b(values?|numbers?|answers?|results?|outputs?|taken|copied|derived|obtained|generated|computed|calculated|created|estimated|archived|verified"
    r"|checked)( \w+)? (from|with|using|by|against|in)\b|\bcompar(e|es|ed|ing|ison)\b", re.I)
# Calls that only hold numbers. What goes into any other call is taken to be an input.
HOLDERS = {"array", "asarray", "Series", "DataFrame", "DataArray", "Dataset", "Quantity", "approx", "list", "tuple", "dict",
           "float", "float64", "param", "stack", "concatenate", "vstack", "hstack", "atleast_1d", "full", "full_like", "repeat", "tile"}
COMPARERS = {"allclose", "isclose", "array_equal", "almost_equal", "all", "any", "abs", "fabs", "max"}
SETTINGS = {"rtol", "atol", "decimal", "rel", "abs", "places", "delta", "tol", "tolerance", "significant", "index", "start",
            "end", "freq", "periods", "name", "maxulp", "nulp", "err_msg", "precision", "check_less_precise"}


@dataclass(frozen=True)
class Group:
    """The expected numbers of one test, or of one table that several tests share."""

    path: str
    line: int
    name: str
    numbers: tuple
    source: str  # the words that name it, or nothing


def find(text, path):
    """Every group of expected numbers in one test file."""
    tree = ast.parse(text)
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    comments = _comments(text)
    groups = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and _looks_calculated(node, text) and _is_expected(node, parents):
            owner = _owner(node, parents)
            groups.setdefault(owner, []).append(node)
    found = []
    for owner, nodes in groups.items():
        given = {node.value for node in ast.walk(owner) if isinstance(node, ast.Constant) and node not in nodes}
        nodes = [node for node in nodes if node.value not in given]  # an input handed back is not an answer
        if not nodes:
            continue
        words = _words(owner, tree, text, comments, parents)
        said = SOURCE.search(words)
        name = getattr(owner, "name", None) or ast.get_source_segment(text, owner).split("=")[0].strip()[:60]
        numbers = tuple(ast.get_source_segment(text, n) for n in sorted(nodes, key=lambda n: (n.lineno, n.col_offset)))
        found.append(Group(path, owner.lineno, name, numbers, said[0] if said else ""))
    return sorted(found, key=lambda g: g.line)


def _looks_calculated(node, text):
    """True for a number somebody had to work out: three digits or more that mean something, and not a year or a round one."""
    return isinstance(node.value, float) and len(_digits(ast.get_source_segment(text, node) or "").rstrip("0")) >= 3


def _digits(number):
    """The digits that say something: 0.0310 has three."""
    return re.sub(r"[eE].*|[._]", "", number).lstrip("0")


def _is_expected(node, parents):
    """Climbs from the number until something says what it is for."""
    child, parent = node, parents.get(node)
    while parent is not None:
        if isinstance(parent, ast.keyword) and parent.arg in SETTINGS:
            return False
        if isinstance(parent, ast.Call) and child is not parent.func:
            name = _called(parent)
            if name.startswith("assert") or name in COMPARERS:
                return True
            if name == "parametrize":
                return _expected_column(node, parent)
            if name not in HOLDERS:
                return False
        if isinstance(parent, ast.Compare):  # a limit, as in x < 3.2, is not an answer
            return any(isinstance(sign, (ast.Eq, ast.NotEq, ast.In)) for sign in parent.ops)
        if isinstance(parent, (ast.Assign, ast.AnnAssign)):
            targets = parent.targets if isinstance(parent, ast.Assign) else [parent.target]
            return any(EXPECTED.search(ast.unparse(target)) for target in targets)
        if isinstance(parent, ast.Return):
            owner = _owner(parent, parents)
            return bool(EXPECTED.search(getattr(owner, "name", "")))
        if isinstance(parent, (ast.stmt, ast.arguments)):
            return False
        child, parent = parent, parents.get(parent)
    return False


def _expected_column(node, call):
    """In parametrize("a, expected", [(1, 2.5), ...]), only the columns with such a name are answers."""
    if len(call.args) < 2:
        return False
    names = call.args[0]
    names = names.value.split(",") if isinstance(names, ast.Constant) and isinstance(names.value, str) else [
        getattr(n, "value", "") for n in getattr(names, "elts", [])]
    for row in getattr(call.args[1], "elts", []):
        cells = [row] if len(names) == 1 else row.args if isinstance(row, ast.Call) else getattr(row, "elts", [])
        for name, cell in zip(names, cells):
            if any(part is node for part in ast.walk(cell)):
                return bool(EXPECTED.search(name.strip()) or name.strip().startswith("out"))
    return False


def _called(call):
    return getattr(call.func, "attr", None) or getattr(call.func, "id", "")


def _owner(node, parents):
    """The test or fixture that a number belongs to, or the statement if it stands outside them."""
    outermost = node
    while parents.get(node) is not None:
        node = parents[node]
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return node
        if isinstance(node, ast.stmt) and not isinstance(node, ast.ClassDef):
            outermost = node
    return outermost


def _comments(text):
    return {token.start[0]: token.string for token in tokenize.generate_tokens(io.StringIO(text).readline)
            if token.type == tokenize.COMMENT}


def _words(owner, tree, text, comments, parents):
    """What is written in, on and just above a test, and at the top of its class and its file."""
    first = min([owner.lineno, *(d.lineno for d in getattr(owner, "decorator_list", []))])
    said = [comments[line] for line in range(first, owner.end_lineno + 1) if line in comments]
    said += _just_above(first, text)
    if isinstance(owner, (ast.FunctionDef, ast.AsyncFunctionDef)):
        said.append(ast.get_docstring(owner) or "")
    around = parents.get(owner)
    while around is not None:
        if isinstance(around, ast.ClassDef):
            said += _just_above(around.lineno, text) + [ast.get_docstring(around) or ""]
        around = parents.get(around)
    said.append(ast.get_docstring(tree) or "")
    if tree.body and not ast.get_docstring(tree):
        said += [comments[line] for line in range(1, tree.body[0].lineno) if line in comments]
    return "\n".join(said)


def _just_above(line, text):
    rows, said = text.splitlines(), []
    while line > 1 and rows[line - 2].lstrip().startswith("#"):
        said.append(rows[line - 2])
        line -= 1
    return said


def read(folder, tests=()):
    """The groups in every test file of a project."""
    folder = Path(folder).resolve()
    files = [folder / t for t in tests] or [folder]
    files = [f for place in files for f in ([place] if place.is_file() else sorted(place.rglob("*.py")))]
    groups = []
    for file in files:
        name = file.relative_to(folder)
        if any(part.startswith(".") for part in name.parts) or not (
                file.name.startswith(("test", "conftest")) or file.stem.endswith("_test")):
            continue
        try:
            groups += find(file.read_text(encoding="utf-8"), str(name))
        except (SyntaxError, UnicodeDecodeError):
            continue
    return groups


def text(groups):
    silent = [g for g in groups if not g.source]
    count, missing = sum(len(g.numbers) for g in groups), sum(len(g.numbers) for g in silent)
    printed = sum(len(_digits(number)) >= 10 for g in silent for number in g.numbers)
    lines = [f"The tests expect {count:,} calculated numbers, in {len(groups)} places.",
             f"For {missing:,} of them, in {len(silent)} places, nothing says where the number came from.",
             f"Of those, {printed:,} have ten digits or more, so a program printed them.", ""]
    if silent:
        lines += ["NO SOURCE NAMED", ""]
        for g in sorted(silent, key=lambda g: (g.path, g.line)):
            shown = ", ".join(g.numbers[:4]) + (f" and {len(g.numbers) - 4} more" if len(g.numbers) > 4 else "")
            lines.append(f"{g.path}:{g.line}  {g.name}: {shown}")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(
        prog="notice.sources", description="Lists the numbers that tests expect, and whether they name a source.")
    parser.add_argument("folder", type=Path, help="the project's folder")
    parser.add_argument("--tests", nargs="*", default=[], help="test files or folders, if not all of them")
    parser.add_argument("--json", type=Path, help="also write the result as data")
    options = parser.parse_args()
    groups = read(options.folder, options.tests)
    print(text(groups))
    if options.json:
        options.json.write_text(json.dumps([asdict(g) for g in groups], indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
