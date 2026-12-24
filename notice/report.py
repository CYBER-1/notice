"""Says what the tests let through, in words a scientist can act on."""

import html
import json
import math
from collections import Counter
from dataclasses import asdict


def text(report, line_of):
    wrong, unchanged = _missed(report)
    lines = [*_summary(report), ""]
    if wrong:
        lines += ["WRONG ANSWERS THAT PASSED", ""]
        for outcome in wrong:
            mistake = outcome.mistake
            lines += [f"{mistake.path}:{mistake.line}  {mistake.meaning}",
                      f"    {line_of(mistake)}",
                      f"    {mistake.before}  became  {mistake.after}",
                      f"    {_effect(outcome.change)}", f"    {_advice(outcome.change)}", ""]
    if unchanged:
        lines += ["NO ANSWER CHANGED", "Either the mistake is harmless, or no test uses data that would show it.", ""]
        lines += [f"{o.mistake.path}:{o.mistake.line}  {o.mistake.before}  became  {o.mistake.after}" for o in unchanged]
        lines.append("")
    if report.unreached:
        lines += ["LINES NO TEST RUNS", *(f"{path}: {numbers}" for path, numbers in _unreached(report)), ""]
    lines.append("NOTICED, BY KIND")
    lines += [f"    {kind:15} {noticed} of {planted}" for kind, noticed, planted in _by_kind(report)]
    return "\n".join(lines) + "\n"


def as_json(report):
    """Everything that was found, for a program to read."""
    return json.dumps({
        "possible": report.possible, "tests": report.tests,
        "planted": len(report.outcomes), "noticed": report.count("noticed"),
        "wrong_answers": report.count("wrong_answer"),
        "outcomes": [asdict(outcome) for outcome in report.outcomes],
        "unreached": [asdict(mistake) for mistake in report.unreached]}, indent=1)


def _missed(report):
    missed = [outcome for outcome in report.outcomes if not outcome.noticed]
    wrong = sorted((o for o in missed if o.change), key=lambda o: -o.change.size)
    return wrong, sorted((o for o in missed if not o.change), key=lambda o: (o.mistake.path, o.mistake.line))


def _summary(report):
    wrong, unchanged = _missed(report)
    first = (f"{_count(len(report.outcomes), 'mistake')} went into the code, one at a time. "
             f"The tests noticed {report.count('noticed')}.")
    second = f"{_count(len(wrong), 'time')}, a test was given a wrong answer and passed."
    if unchanged:
        second += f" The other {len(unchanged)} changed no answer that a test was given."
    third = f"The code has {_count(report.possible, 'place')} for mistakes like these in lines that the tests run"
    third += f", and {len(report.unreached):,} more in lines that no test runs." if report.unreached else "."
    return first, second, third


def _unreached(report):
    lines = {}
    for mistake in report.unreached:
        lines.setdefault(mistake.path, set()).add(mistake.line)
    return [(path, ", ".join(map(str, sorted(found)))) for path, found in sorted(lines.items())]


def _by_kind(report):
    planted = Counter(outcome.mistake.kind for outcome in report.outcomes)
    noticed = Counter(outcome.mistake.kind for outcome in report.outcomes if outcome.noticed)
    return [(kind, noticed[kind], planted[kind]) for kind in sorted(planted)]


def _effect(change):
    name = change.test.split("::")[-1]
    who = f"The tests that share {name.removesuffix(' fixture')}" if name.endswith(" fixture") else name
    return f"{change.function} gave {_number(change.after)}, not {_number(change.before)}. {who} passed."


def _advice(change):
    share = 0.1 if change.size >= 0.1 else 10.0 ** math.floor(math.log10(change.size))
    percent = f"{share * 100:.6f}".rstrip("0").rstrip(".")
    return f"A test that checks this number to within {percent}% would notice."


def _number(value):
    if not math.isfinite(value):
        return "no number" if math.isnan(value) else "infinity"
    if value == 0 or 0.001 <= abs(value) < 1e6:
        return f"{value:.4g}" if abs(value) < 1e4 else f"{value:,.0f}"
    return f"{value:.3g}"


def _count(number, noun):
    return f"{number:,} {noun}{'' if number == 1 else 's'}"
