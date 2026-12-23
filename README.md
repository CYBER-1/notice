# Notice

Puts realistic mistakes into research code, one at a time, and shows which wrong answers the tests let through.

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

## What it does

1. It runs your tests once to see which test runs which line, and again to record every number your package hands to a test.
2. It makes one small mistake in a copy of the code: a minus sign lost, a decimal point moved, degrees read as radians, n where it should be n − 1.
3. It runs the tests that reach that line.
4. If they all pass, it compares the numbers they were given with the numbers they should have been given.

So each mistake ends in one of three ways. The tests noticed. A test was given a wrong answer and passed. Or no answer changed, which means the mistake is harmless or no test uses data that would show it.

Your project is only read. The mistakes go into temporary copies.

## The mistakes

| Kind | Example |
|---|---|
| sign | `a - b` becomes `b - a` |
| conversion | `rh / 100` becomes `rh * 100` |
| decimal point | `0.14` becomes `1.4` |
| factor of two | `0.5 * m * v**2` becomes `m * v**2` |
| power | `r**2` becomes `r`, or a square root is dropped |
| angle | `sin(radians(t))` becomes `sin(t)` |
| logarithm | `log` becomes `log10` |
| ddof | dividing by n becomes dividing by n − 1 |
| summary | `mean` becomes `median`, or missing values are no longer skipped |
| axis | rows and columns are swapped |
| boundary | `<` becomes `<=` |
| off by one | the last step of a loop is skipped |
| shared data | the caller's data is changed in place |

It leaves out changes that cannot matter, such as swapping `a - b` inside a square.

## Install

Python 3.10 or newer, with `pytest` 8.2 or newer and `pytest-cov`, in the environment that already runs your tests. There is nothing else to install.

```
python -m notice . mypackage --count 200 --page report.html
```

`--page` writes the report as a web page and `--json` as data. `--tests` picks test files, `--pytest` passes options on to pytest, and `--workers` sets how many copies run at once.

## What it cannot tell you

- **It does not find errors.** It finds places where an error would not be noticed. Whether the code there is right still takes a person and the original paper.
- **It only makes the mistakes in the table.** A wrong equation copied correctly from the wrong paper is not one of them.
- **It sees what your package returns to a test.** Numbers a test reads some other way, such as from a file, are not compared.
- **A mistake that no test noticed may be harmless.** The report says when no answer changed, and the rest is your call.
- **It needs tests that pass and that give the same answers every time.** Answers that depend on chance are left out.

## Checking the tool itself

```
python -m unittest tests.test_notice
```

## Earlier work

The idea of planting mistakes to judge tests is from the 1970s and is called mutation testing. [mutmut](https://github.com/boxed/mutmut) and [Cosmic Ray](https://github.com/sixty-north/cosmic-ray) do it for Python in general. Notice differs in two ways. It makes the mistakes that people make in calculations, and it reports the wrong number that a test accepted.

## Licence

MIT
