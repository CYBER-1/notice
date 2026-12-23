"""The same report as a web page that needs nothing else to open."""

from html import escape

from .report import _advice, _by_kind, _effect, _missed, _summary, _unreached

STYLE = """
:root { color-scheme: light dark; --page: light-dark(#fbfaf7, #161615); --ink: light-dark(#1c1b19, #eae7e0);
  --soft: light-dark(#67635b, #a19c91); --line: light-dark(#dcd8ce, #383530); --bad: light-dark(#a3271c, #ff9486);
  --quiet: light-dark(#cfcabd, #4a4640) }
* { box-sizing: border-box }
body { margin: 0; background: var(--page); color: var(--ink); font: 1rem/1.5 system-ui, sans-serif }
main { max-width: 46rem; margin: 0 auto; padding: 3rem 1.25rem 5rem }
h1 { font-size: 1.75rem; line-height: 1.2; margin: 0 0 1rem; text-wrap: balance }
h2 { font-size: 1.25rem; margin: 3rem 0 .25rem } h3 { font-size: 1rem; margin: 0 }
p { margin: .5rem 0; max-width: 40rem } .soft { color: var(--soft) } a { color: inherit }
.squares { display: flex; flex-wrap: wrap; gap: .25rem; margin: 1.75rem 0 .75rem; padding: 0; list-style: none }
.squares > * { display: block; width: .875rem; height: .875rem; border-radius: .125rem; background: var(--quiet) }
.squares > .wrong { background: var(--bad) } .squares > .same { background: none; border: 1px solid var(--soft) }
.key { display: flex; flex-wrap: wrap; gap: .25rem 1.25rem; font-size: .875rem; color: var(--soft) }
.key span { display: flex; align-items: center; gap: .5rem }
.key i { width: .75rem; height: .75rem; border-radius: .125rem; background: var(--quiet) }
.key .wrong { background: var(--bad) } .key .same { background: none; border: 1px solid var(--soft) }
article { border-top: 1px solid var(--line); padding: 1.25rem 0; scroll-margin-top: 1rem } article:target h3 { color: var(--bad) }
code { font: .875rem ui-monospace, monospace }
pre { overflow-x: auto; margin: .5rem 0; font: .875rem/1.6 ui-monospace, monospace }
del { color: var(--soft) } ins { color: var(--bad); text-decoration: none; font-weight: 600 }
summary { cursor: pointer; padding: .5rem 0 } details pre { border-top: 1px solid var(--line); margin: 0; padding: .75rem 0 }
table { border-collapse: collapse; width: 100%; max-width: 24rem }
td, th { text-align: left; padding: .5rem 0; border-top: 1px solid var(--line); font-weight: 400 }
td { text-align: right; font-variant-numeric: tabular-nums }
"""


def write(package, report, line_of):
    wrong, unchanged = _missed(report)
    first, second, third = map(escape, _summary(report))
    title = escape(f"Would the tests of {package} notice?")
    squares = "".join(
        f'<a class="wrong" href="#w{number}" title="{escape(outcome.mistake.meaning)}"></a>'
        for number, outcome in enumerate(wrong))
    squares += '<span class="same"></span>' * len(unchanged) + "<span></span>" * report.count("noticed")
    parts = [f"<h1>{title}</h1><p>{first} {second}</p><p class='soft'>{third}</p>",
             f'<div class="squares" aria-hidden="true">{squares}</div>',
             '<p class="key"><span><i class="wrong"></i>Wrong answer, tests passed</span>'
             '<span><i class="same"></i>No answer changed</span><span><i></i>Noticed</span></p>']
    if wrong:
        parts.append("<h2>Wrong answers that passed</h2><p class='soft'>Largest change first.</p>")
        parts += [_card(number, outcome, line_of) for number, outcome in enumerate(wrong)]
    if unchanged:
        parts.append("<h2>No answer changed</h2><p class='soft'>Either the mistake is harmless, or no test uses "
                     f"data that would show it.</p><details><summary>Show all {len(unchanged)}</summary>")
        parts += [f"<pre>{escape(o.mistake.path)}:{o.mistake.line}\n{_shown(o.mistake, line_of)}</pre>"
                  for o in unchanged]
        parts.append("</details>")
    if report.unreached:
        parts.append("<h2>Lines no test runs</h2><p class='soft'>A mistake here would pass, because nothing looks.</p>")
        parts += [f"<p><code>{escape(path)}</code>: {numbers}</p>" for path, numbers in _unreached(report)]
    rows = "".join(f"<tr><th scope='row'>{kind.capitalize()}</th><td>{noticed} of {planted}</td></tr>"
                   for kind, noticed, planted in _by_kind(report))
    parts.append(f"<h2>Noticed, by kind</h2><table>{rows}</table>")
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{title}</title><style>{STYLE}</style></head><body><main>{''.join(parts)}</main></body></html>")


def _card(number, outcome, line_of):
    mistake = outcome.mistake
    meaning = mistake.meaning[0].upper() + mistake.meaning[1:]
    return (f'<article id="w{number}"><h3>{escape(meaning)}</h3><pre>{_shown(mistake, line_of)}</pre>'
            f"<p>{escape(_effect(outcome.change))}</p><p class='soft'>{escape(_advice(outcome.change))} "
            f"{escape(mistake.path)}, line {mistake.line}.</p></article>")


def _shown(mistake, line_of):
    """The line of code, with the original part crossed out and the mistake after it."""
    before, after = escape(mistake.before), escape(mistake.after)
    return escape(line_of(mistake)).replace(before, f"<del>{before}</del> <ins>{after}</ins>", 1)
