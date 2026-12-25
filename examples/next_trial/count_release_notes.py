"""How many past errors could the next trial choose from? python count_release_notes.py [counts.json]

Reads the release notes inside the source packages on PyPI and counts the entries since 2021 that contain the word
wrong or incorrect. It prints numbers only. Nobody should read the entries before the rule for picking them is frozen.
"""

import concurrent.futures
import fnmatch
import io
import json
import re
import sys
import tarfile
import urllib.request

SINCE = 2021
WORDS = re.compile(r"\b(wrong|incorrect)(ly)?\b", re.IGNORECASE)
VERSION = re.compile(r"(?<![\d.])v?(\d+\.\d+(?:\.\d+)?)(?!\d)")
UNDERLINE = re.compile(r"[=\-~^\"*#]{4,}\s*$")

# where each package keeps its notes: one file for all releases, or one file for each
PACKAGES = {
    "astropy": "CHANGES.rst",
    "photutils": "CHANGES.rst",
    "specutils": "CHANGES.rst",
    "sunpy": "CHANGELOG.rst",
    "obspy": "CHANGELOG.txt",
    "xclim": "CHANGELOG.rst",
    "MDAnalysis": "CHANGELOG",
    "scikit-bio": "CHANGELOG.md",
    "qutip": "doc/changelog.rst",
    "pyproj": "docs/history.rst",
    "xarray-spatial": "CHANGELOG.md",
    "lmfit": "doc/whatsnew.rst",
    "plasmapy": "docs/changelog/*.rst",
    "nilearn": "doc/changes/*.rst",
    "dipy": "doc/release_notes/*.rst",
    "statsmodels": "docs/source/release/version*.rst",
    "scikit-image": "doc/source/release_notes/release_*.rst",
}


def fetch(address):
    with urllib.request.urlopen(address, timeout=100) as answer:
        return answer.read()


def count(name):
    """The number of entries since 2021, and how many of them speak of something wrong."""
    about = json.loads(fetch(f"https://pypi.org/pypi/{name}/json"))
    years = {version: int(files[0]["upload_time"][:4]) for version, files in about["releases"].items() if files}
    source = next(file["url"] for file in about["urls"] if file["packagetype"] == "sdist")
    entries = set()
    with tarfile.open(fileobj=io.BytesIO(fetch(source))) as package:
        for member in package:
            path = member.name.partition("/")[2]
            if member.isfile() and fnmatch.fnmatch(path, PACKAGES[name]):
                text = package.extractfile(member).read().decode(errors="replace")
                alone = "*" in PACKAGES[name]
                named = VERSION.search(path.rpartition("/")[2]) if alone else None
                entries |= set(read(text, years, name, year_of(named[1], years) if named else None, alone))
    return len(entries), sum(bool(WORDS.search(entry)) for entry in entries)


def year_of(version, years):
    return years.get(version) or years.get(f"{version}.0") or years.get(version.removesuffix(".0"))


def read(text, years, name, year, alone):
    """The entries of a file of release notes: every bullet or paragraph below the heading of a release since 2021."""
    lines, entry = text.split("\n"), []
    for line, after in zip(lines, [*lines[1:], ""]):
        release = None if alone else heading(line, after, name)
        release = release and year_of(release, years)
        if (release or not line.strip() or re.match(r"\s*[-*+]\s", line)) and entry:
            if year and year >= SINCE:
                yield " ".join(entry)
            entry = []
        if release:
            year = release
        elif line.strip():
            entry.append(line.strip())
    if entry and year and year >= SINCE:
        yield " ".join(entry)


def heading(line, after, name):
    """The release that a line is the heading of, or None."""
    if name == "MDAnalysis":
        found = re.match(r"\s*\*\s+(\d+\.\d+\.\d+)\s*$", line)
    elif UNDERLINE.match(after) or line.startswith("#") or (name == "obspy" and line[:1].strip()):
        found = VERSION.search(line)
    else:
        found = None
    return found and found[1]


def main():
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        counts = dict(zip(PACKAGES, pool.map(count, PACKAGES)))
    for name, (entries, wrong) in counts.items():
        print(f"{name:16}{entries:6,} entries{wrong:5} with wrong or incorrect")
    print(f"{len(counts)} packages, {sum(wrong for _, wrong in counts.values())} entries to choose from")
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w") as file:
            json.dump({name: wrong for name, (_, wrong) in counts.items()}, file, indent=1)


if __name__ == "__main__":
    main()
