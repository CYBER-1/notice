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
