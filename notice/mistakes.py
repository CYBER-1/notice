"""The mistakes: each is one that scientists make and code review misses."""

import ast
from dataclasses import dataclass
from decimal import Decimal

STATISTICS = {"std", "var", "nanstd", "nanvar"}
AVERAGES = {"mean": "median", "median": "mean", "nanmean": "mean", "nanmedian": "median",
            "nansum": "sum", "nanstd": "std", "nanvar": "var"}
LOGS = {"log": "log10", "log10": "log", "log2": "log"}
TO_RADIANS = {"radians", "deg2rad"}
TO_DEGREES = {"degrees", "rad2deg"}
BOUNDARIES = {ast.Lt: "<=", ast.LtE: "<", ast.Gt: ">=", ast.GtE: ">"}
ARRAYS = {"np", "numpy", "scipy", "math", "stats", "xp", "jnp"}
LIMITS = {"maximum", "minimum", "fmax", "fmin", "max", "min"}
SIZES = {"abs", "fabs", "absolute"}
# Numbers that turn one unit into another, besides powers of ten.
UNITS = {12, 24, 60, 365, 1440, 3600, 8760, 86400, 3.6, 0.0864}
TABLE = 8  # more numbers than this in one list are data, and count as one place


@dataclass(frozen=True)
class Mistake:
    """One change to one line, and what it means in words."""

    path: str
    line: int
    start: int  # position in the file
    end: int
    before: str
    after: str
    kind: str
    meaning: str


def find(source, path):
    """Every mistake that could be planted in a Python file."""
    tree = ast.parse(source)
    parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    starts = [0]
    for line in source.encode().splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    data = source.encode()
    in_tables = _table_entries(tree, parents)
    found = []

    def text(node):
        return data[place(node)[0]:place(node)[1]].decode()

    def place(node):
        return (starts[node.lineno - 1] + node.col_offset,
                starts[node.end_lineno - 1] + node.end_col_offset)

    def add(node, after, kind, meaning):
        start, end = place(node)
        before = data[start:end].decode()
        if before != after and "\n" not in before:
            found.append(Mistake(path, node.lineno, start, end, before, after, kind, meaning))

    for node in ast.walk(tree):
        if not hasattr(node, "lineno") or _in_annotation(node, parents):
            continue
        if isinstance(node, ast.Call):
            _calls(node, text, add)
        elif isinstance(node, ast.BinOp):
            _arithmetic(node, text, add, _hides_sign(parents.get(node)))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            if not isinstance(node.operand, ast.Constant):
                add(node, _whole(node.operand, text), "sign", "a minus sign is lost")
        elif isinstance(node, ast.Compare) and len(node.ops) == 1:
            if type(node.ops[0]) in BOUNDARIES:
                add(node, f"{_whole(node.left, text)} {BOUNDARIES[type(node.ops[0])]} "
                          f"{_whole(node.comparators[0], text)}",
                    "boundary", "the edge case falls on the other side")
        elif isinstance(node, ast.Slice) and node.step is None:
            _slices(node, text, add)
        elif isinstance(node, ast.Constant) and isinstance(node.value, float) and node.value and node not in in_tables:
            add(node, _slipped(text(node)), "decimal point", "a decimal point is in the wrong place")
    return found


def _in_annotation(node, parents):
    while node in parents:
        parent = parents[node]
        if getattr(parent, "annotation", None) is node or getattr(parent, "returns", None) is node:
            return True
        node = parent
    return False


def _table_entries(tree, parents):
    """The numbers in long lists of numbers, apart from the middle one of each list."""
    lists = (ast.List, ast.Tuple, ast.Dict, ast.Set)
    entries = set()
    for table in ast.walk(tree):
        if isinstance(table, lists) and not isinstance(parents.get(table), lists):
            numbers = [node for node in ast.walk(table) if isinstance(node, ast.Constant) and isinstance(node.value, float)]
            if len(numbers) > TABLE:
                numbers.sort(key=lambda node: (node.lineno, node.col_offset))
                entries.update(numbers[:len(numbers) // 2] + numbers[len(numbers) // 2 + 1:])
    return entries


def _hides_sign(parent):
    """True inside a square or an absolute value, where the order of a difference is harmless."""
    if isinstance(parent, ast.BinOp) and isinstance(parent.op, ast.Pow):
        return isinstance(parent.right, ast.Constant) and parent.right.value in (2, 4)
    return isinstance(parent, ast.Call) and getattr(
        parent.func, "attr", getattr(parent.func, "id", None)) in ("abs", "fabs", "absolute", "square")


def _calls(node, text, add):
    name = getattr(node.func, "attr", getattr(node.func, "id", None))
    owner = getattr(getattr(node.func, "value", None), "id", None)
    numeric = owner in ARRAYS or isinstance(node.func, ast.Name)
    if isinstance(node.func, ast.Attribute):
        prefix = text(node.func)[:-len(name)]
    else:
        prefix = ""
    arguments = ", ".join(map(text, list(node.args) + node.keywords))

    if name in STATISTICS:
        freedom = [k for k in node.keywords if k.arg == "ddof"]
        if freedom:
            other = "0" if text(freedom[0].value) == "1" else "1"
            add(freedom[0].value, other, "ddof", "divides by n where it should divide by n - 1, or the reverse")
        elif arguments and numeric:
            add(node, f"{text(node.func)}({arguments}, ddof=1)", "ddof",
                "divides by n - 1 where it should divide by n")
    if name in AVERAGES and owner in ARRAYS:
        add(node.func, prefix + AVERAGES[name], "summary",
            f"{AVERAGES[name]} is used in place of {name}")
    if name in LOGS and numeric and len(node.args) == 1:
        if isinstance(node.func, ast.Attribute):
            add(node.func, prefix + LOGS[name], "logarithm", f"{LOGS[name]} is used in place of {name}")
    if name in TO_RADIANS | TO_DEGREES and len(node.args) == 1:
        add(node, _whole(node.args[0], text), "angle", "degrees and radians are mixed up")
    if name == "sqrt" and len(node.args) == 1:
        add(node, _whole(node.args[0], text), "power", "a square root is left out")
    if name in SIZES and len(node.args) == 1 and (numeric or owner is None):
        add(node, _whole(node.args[0], text), "sign", "a minus sign is no longer taken off")
    if name in LIMITS and numeric and len(node.args) == 2:
        free = [argument for argument in node.args if not _is_number(argument)]
        if len(free) == 1:
            add(node, _whole(free[0], text), "limit", "a limit is left out")
    if name == "clip" and node.args and owner in ARRAYS:
        add(node, _whole(node.args[0], text), "limit", "a limit is left out")
    elif name == "clip" and isinstance(node.func, ast.Attribute):
        add(node, _whole(node.func.value, text), "limit", "a limit is left out")
    if name == "range" and node.args and not node.keywords:
        end = node.args[0] if len(node.args) == 1 else node.args[1]
        add(end, f"{_whole(end, text)} - 1", "off by one", "the last step of a loop is skipped")
    if name == "copy" and not node.args and isinstance(node.func, ast.Attribute):
        add(node, text(node.func.value), "shared data", "the caller's data is changed in place")
    for keyword in node.keywords:
        if keyword.arg == "axis" and text(keyword.value) in ("0", "1", "-1"):
            add(keyword.value, "1" if text(keyword.value) == "0" else "0", "axis",
                "rows and columns are mixed up")


def _arithmetic(node, text, add, sign_hidden):
    if isinstance(node.op, ast.Mod) or _is_text(node.left) or _is_text(node.right):
        return
    left, right = _whole(node.left, text), _whole(node.right, text)
    if isinstance(node.op, ast.Sub):
        if not sign_hidden:
            add(node, f"({right} - {left})", "sign", "a difference is taken the wrong way round")
    elif isinstance(node.op, ast.Add):
        if any(map(_is_calculated, (node.left, node.right))):
            sum_after = isinstance(node.right, ast.BinOp) and isinstance(node.right.op, (ast.Add, ast.Sub))
            add(node, f"{text(node.left)} - {right if sum_after else text(node.right)}", "sign", "a plus became a minus")
    elif isinstance(node.op, ast.Pow) and right == "2":
        add(node, left, "power", "a square is left out")
    elif isinstance(node.op, (ast.Mult, ast.Div)):
        for side, other in ((node.left, right), (node.right, left)):
            if isinstance(side, ast.Constant) and side.value in (2, 0.5, 2.0):
                if isinstance(node.op, ast.Mult) or side is node.right:
                    add(node, other, "factor of two", "a factor of two is left out")
                    return
        if isinstance(node.op, ast.Div):
            add(node, f"({left} * {right})", "conversion", "multiplies where it should divide")
        elif any(map(_is_unit, (node.left, node.right))):
            first, second = (right, left) if _is_unit(node.left) else (left, right)
            add(node, f"({first} / {second})", "conversion", "divides where it should multiply")


def _is_number(node):
    if isinstance(node, ast.UnaryOp):
        node = node.operand
    return isinstance(node, ast.Constant) and isinstance(node.value, (int, float))


def _is_calculated(node):
    """True for a decimal number, or for something multiplied, divided or raised to a power."""
    return isinstance(node, ast.Constant) and isinstance(node.value, float) or (
        isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Div, ast.Pow)))


def _is_unit(node):
    """True for a number that changes the unit, such as 1000 or 3600."""
    if not isinstance(node, ast.Constant) or not isinstance(node.value, (int, float)) or node.value <= 0:
        return False
    digits = Decimal(str(node.value)).normalize().as_tuple().digits
    return node.value in UNITS or digits == (1,) and node.value != 1


def _whole(node, text):
    """The text of one side of a sum, in brackets where it needs them."""
    simple = (ast.Name, ast.Constant, ast.Attribute, ast.Call, ast.Subscript)
    return text(node) if isinstance(node, simple) else f"({text(node)})"


def _slipped(number):
    """0.14 becomes 1.4, and 1e-6 becomes 1e-5."""
    moved = Decimal(number.replace("_", "")).scaleb(1)
    return f"{moved}".replace("E", "e") if "e" in number.lower() else f"{moved:f}"


def _is_text(node):
    return isinstance(node, (ast.JoinedStr, ast.List)) or (
        isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)))


def _slices(node, text, add):
    if node.lower is None and node.upper is not None and isinstance(node.upper, ast.UnaryOp):
        add(node, ":", "off by one", "the last items are not left out")
    elif node.upper is None and isinstance(node.lower, ast.Constant) and node.lower.value == 1:
        add(node, ":", "off by one", "the first item is not left out")
