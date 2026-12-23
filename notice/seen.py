"""Runs inside pytest. Keeps the numbers that the package hands to each test.

It is copied next to the project as notice_seen.py and loaded with -p, so it may
import nothing from the rest of this tool. NumPy is optional.
"""

import os
import pickle
import sys
from pathlib import Path

import pytest

OUTPUT = os.environ.get("NOTICE_SEEN")
PACKAGE = os.environ.get("NOTICE_PACKAGE", "")
MOST_NUMBERS = 200_000  # per answer, so that one huge array cannot fill the memory

answers = {}  # {test or shared fixture: [(function, [numbers]), ...]}
sharing = {}  # {shared fixture: [test, ...]}
_current = None
_places = {}


def _place(filename):
    """Says whether a file is a test, part of the package, or neither."""
    if filename not in _places:
        path = Path(filename)
        inside = os.path.realpath(filename).startswith(PACKAGE)
        root = os.path.realpath(os.getcwd()) + os.sep
        is_test = os.path.realpath(filename).startswith(root) and (
            path.name.startswith(("test", "conftest")) or path.stem.endswith("_test")
            or "tests" in path.parts or "test" in path.parts)
        _places[filename] = "test" if is_test else "package" if inside else ""
    return _places[filename]


def _parts(value):
    """Splits a table into its columns, so that one large column cannot hide a small one."""
    columns = getattr(value, "data_vars", None)  # xarray
    if columns is None and hasattr(value, "columns"):  # pandas
        columns = {name: value.iloc[:, place] for place, name in enumerate(value.columns)}
    if columns is None and isinstance(value, dict):
        columns = value
    if columns is None:
        return [("", value)]
    return [(f" ({name})", part) for name, part in columns.items()]


def numbers(value, depth=0):
    """The numbers in an answer as one flat list, or None if it holds none."""
    if isinstance(value, bool):
        return [float(value)]
    if isinstance(value, (int, float)):
        return [_real(value)]
    if isinstance(value, complex):
        return [value.real, value.imag]
    if isinstance(value, str) or value is None or depth > 4:
        return None
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, (list, tuple)):
        parts = [numbers(item, depth + 1) for item in value[:MOST_NUMBERS]]
        return [n for part in parts if part for n in part] or None
    try:  # NumPy, pandas and xarray all answer to __array__
        import numpy

        array = numpy.asarray(value)
    except Exception:
        return None
    if array.dtype.kind == "O":
        return None
    if array.dtype.kind == "c":
        array = numpy.stack([array.real, array.imag])
    if array.dtype.kind not in "biuf":
        return None
    return [float(n) for n in array.ravel()[:MOST_NUMBERS]] or None


def _real(value):
    try:
        return float(value)
    except OverflowError:
        return float("inf")


def _watch(frame, event, value):
    if event != "return" or value is None or _current is None:
        return
    caller = frame.f_back
    if (caller is not None and _place(frame.f_code.co_filename) == "package"
            and _place(caller.f_code.co_filename) == "test"):
        sys.setprofile(None)
        try:
            for name, part in _parts(value):
                found = numbers(part)
                if found:
                    answers[_current].append((frame.f_code.co_name + name, found))
        finally:
            sys.setprofile(_watch)


def _fixture(definition):
    return f"{definition.baseid}::{definition.argname} fixture"


def pytest_collection_finish(session):
    """Notes which tests share a fixture. It runs once, before whichever of them comes first."""
    for item in session.items:
        for definitions in getattr(item, "_fixtureinfo").name2fixturedefs.values():
            for definition in definitions:
                if definition.scope != "function":
                    sharing.setdefault(_fixture(definition), []).append(item.nodeid)


def _recording(name):
    global _current
    outer, _current = _current, name
    answers.setdefault(name, [])
    sys.setprofile(_watch)
    yield
    _current = outer
    if outer is None:
        sys.setprofile(None)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_setup(item):
    yield from _recording(item.nodeid)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    yield from _recording(item.nodeid)


@pytest.hookimpl(hookwrapper=True)
def pytest_fixture_setup(fixturedef):
    if fixturedef.scope == "function":
        yield
    else:
        yield from _recording(_fixture(fixturedef))


def pytest_sessionfinish():
    if OUTPUT:
        with open(OUTPUT, "wb") as file:
            pickle.dump((answers, sharing), file)
