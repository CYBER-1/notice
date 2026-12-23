# Past errors in pvlib

[pvlib](https://github.com/pvlib/pvlib-python) calculates what a solar power plant should produce. Its release notes are careful, so they are a good record of what went wrong in a well-tested package.

The question: do real errors sit where this tool says a mistake would not be noticed?

## The rule, written before anything was run

1. Take every bug fix in the release notes from version 0.9.0 (September 2021) to 0.16.3 (December 2026) that says a function returned a wrong number.
2. Leave out missing values, crashes, reading or naming of data, rounding, convergence and time zones.
3. Leave out fixes that changed more than 40 lines of the package, because the wrong line cannot be told from the rest.
4. Go back to the commit just before each fix. The lines of the package that the fix changed or removed are the wrong lines.
5. Plant every mistake the tool knows in the wrong lines, and 20 mistakes at random places in the rest of the same files. Run the tests that reach each line, as those tests were at the time.
6. Compare how often the tests failed to notice.

The cases are in `cases.json`. Run them with `python run.py path/to/pvlib-python`.

## What changed after the first two cases

The first two cases showed that the tool could not make the mistakes that people had really made there: a multiplication that should have been a division, and a limit in the wrong place. So it learned both of those, along with a lost absolute value and a plus that becomes a minus. It also learned to count a long table of numbers as one place, because one table of coefficients had taken up nearly all the random places.

Then every case was run again from the start. That makes this a first look and not a fair trial. In a fair trial the tool would be fixed before anyone had read the errors.
