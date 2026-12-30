# Notice

Puts realistic mistakes into research code, one at a time, and shows which wrong answers the tests let through.

![A pool filled to the brim. A number in a formula has been made ten times too large, a year's evaporation comes to 2,139 mm in place of 915 mm, and all 41 tests pass.](docs/pool.jpg)

```
python -m notice path/to/project package_name
```

```
pyet/temperature.py:267  multiplies where it should divide
    pet = c * (dl / 12) ** 2 * pt
    dl / 12  became  (dl * 12)
    calculate_all (Hamon) gave 63,560, not 3.065. test_calculate_all passed.
    A test that checks this number to within 10% would notice.
```

That is a real result. A day's evaporation came out at 63 metres of water instead of 3 millimetres, and every test passed.

You can make thirteen mistakes in pyet yourself at [cyber-1.github.io/notice](https://cyber-1.github.io/notice/), and read what an AI wrote when it was asked for tests at [cyber-1.github.io/notice/all-fine](https://cyber-1.github.io/notice/all-fine/).

## What it does

1. It runs your tests once to see which test runs which line, and again to record every number your package hands to a test.
2. It makes one small mistake in a copy of the code: a minus sign lost, a decimal point moved, degrees read as radians, n where it should be n − 1.
3. It runs the tests that reach that line. If they all pass, it runs the rest of the tests too, unless you add `--quick`.
4. If every test passes, it compares the numbers they were given with the numbers they should have been given.

So each mistake ends in one of three ways. The tests noticed. A test was given a wrong answer and passed. Or no answer changed, which means the mistake is harmless or no test uses data that would show it.

Your project is only read. The mistakes go into temporary copies.

## The mistakes

| Kind | Example |
|---|---|
| sign | `a - b` becomes `b - a`, `a + 2.5 * b` becomes `a - 2.5 * b`, or `abs` is dropped |
| conversion | `rh / 100` becomes `rh * 100`, or the reverse |
| decimal point | `0.14` becomes `1.4` |
| factor of two | `0.5 * m * v**2` becomes `m * v**2` |
| power | `r**2` becomes `r`, or a square root is dropped |
| angle | `sin(radians(t))` becomes `sin(t)` |
| logarithm | `log` becomes `log10` |
| ddof | dividing by n becomes dividing by n − 1 |
| summary | `mean` becomes `median`, or missing values are no longer skipped |
| axis | rows and columns are swapped |
| boundary | `<` becomes `<=` |
| limit | `max(x, 0)` becomes `x` |
| off by one | the last step of a loop is skipped |
| shared data | the caller's data is changed in place |

A list of more than eight numbers counts as one place, so a long table of coefficients does not crowd out the rest.

It leaves out changes that cannot matter, such as swapping `a - b` inside a square.

## Install

Python 3.10 or newer, with `pytest` 8.2 or newer and `pytest-cov`, in the environment that already runs your tests. There is nothing else to install.

```
python -m notice . mypackage --count 200 --page report.html
```

`--page` writes the report as a web page and `--json` as data. `--tests` picks test files, `--pytest` passes options on to pytest, and `--workers` sets how many copies run at once.

## Checking a change, such as one an AI assistant wrote

```
python -m notice . mypackage --changed main
```

This only makes mistakes in the lines that differ from `main`. If the new tests let most of them through, they do not test the new code, however many there are.

## Where the expected answers came from

Planting mistakes has a blind spot. A test that was written by copying down what the program printed will notice every change, but not an error that was there from the start. The only defence is an expected answer from somewhere else, and a note that says where.

```
python -m notice.sources path/to/project
```

This runs nothing. It lists the calculated numbers that the tests expect and says which of them name a source: a paper, a table, another program, a sum done by hand. A number without one may well be right. It means the next reader cannot tell.

## What it cannot tell you

- **It does not find errors.** It finds places where an error would not be noticed. Whether the code there is right still takes a person and the original paper.
- **It only makes the mistakes in the table.** A wrong equation copied correctly from the wrong paper is not one of them.
- **It cannot tell you what you forgot to test.** A formula can pass every check here and still go wrong at night, below zero or before 1582, if no test ever tries it.
- **It sees what your package returns to a test.** Numbers a test reads some other way, such as from a file, are not compared.
- **A mistake that no test noticed may be harmless.** The report says when no answer changed, and the rest is your call.
- **It needs tests that pass and that give the same answers every time.** Answers that depend on chance are left out.

## Tried on real errors

`examples/pyet` is about pyet, a package for evaporation formulas. A correction made there in December 2022 was lost again in the next release, and every test passed. Notice, run on the release of 2022, puts twelve mistakes into that formula, one of them in the number that was later lost. The tests notice none. In the newest release, with the formula put right, they notice 8 of 13 and let three wrong answers through. Two of those are the numbers that were really lost. The folder also has eight tests worked out from published equations, which catch all three.

`examples/past_errors` is a check on 16 wrong answers that were found and corrected in pvlib, a well-tested package for solar power. It is less flattering. The tool would have marked 5 of the 16. In 4 the tests had the wrong answer written down as the right one, and in 7 no test had tried the input that went wrong. That is why `notice.sources` exists.

`examples/next_trial` counts how many past errors a second trial could choose from, in 17 other packages.

`examples/reports` has the reports on all five packages as text: pyet before and after the corrections, HydroErr, windpowerlib, and 200 places each in pingouin and pvlib.

## Checking the tool itself

```
python -m unittest tests.test_notice tests.test_sources
```

## Earlier work

The idea of planting mistakes to judge tests is from the 1970s and is called mutation testing. [mutmut](https://github.com/boxed/mutmut) and [Cosmic Ray](https://github.com/sixty-north/cosmic-ray) do it for Python in general. Notice differs in two ways. It makes the mistakes that people make in calculations, and it reports the wrong number that a test accepted.

## Licence

MIT
