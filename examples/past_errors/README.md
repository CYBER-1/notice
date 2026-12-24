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

The cases are in `cases.json`. Run them with `python run.py path/to/pvlib-python`. The results are in `results/`.

## What changed after the first two cases

The first two cases showed that the tool could not make the mistakes that people had really made there: a multiplication that should have been a division, and a limit in the wrong place. So it learned both of those, along with a lost absolute value and a plus that becomes a minus. It also learned to count a long table of numbers as one place, because one table of coefficients had taken up nearly all the random places.

Then every case was run again from the start. That makes this a first look and not a fair trial. In a fair trial the tool would be fixed before anyone had read the errors.

## What came out

Sixteen errors fit the rule.

| | Mistakes planted | Noticed |
|---|---|---|
| In the lines that turned out to be wrong | 21 | 17 (81%) |
| Elsewhere in the same files | 283 | 230 (81%) |

**The answer to the question is no.** In a package tested this well, the lines that turned out to be wrong are guarded as closely as the lines around them. In five cases there was at least one wrong line where a mistake would have passed (1216, 1273, 2322, 2359 and 2725). That is five of sixteen, and about what chance would give.

So how did sixteen wrong answers get past tests that notice four mistakes in five? The second script, `old_tests.py`, runs the tests as they were before each fix on the program as it was after it. A test that fails there may have had the wrong answer written into it. Each failure, and each fix, was then read by hand.

| How it got through | Cases |
|---|---|
| A mistake in that line would not have been noticed | 1216, 1273, 2322, 2359, 2725 |
| A test held the wrong answer in place | 1969, 2019, 2712, 2745 |
| No test had tried the input or setting that went wrong | 1239, 1242, 1349, 1733, 2249, 2550, 2978 |

The second group is the one to think about. In case 2019, `test_sapm` expected 3.1880204359100004, which is what the wrong equation printed. The fix had to change the equation and the test together. In three of the four, nothing in the test said where the number had come from. In the fourth, the note said it had been calculated by hand, with the same error in it.

Of the old tests in case 2359, one also fails on the corrected program. That is because the kind of input it gives is no longer accepted, not because it expected a wrong number.

## Where the answers come from

`python -m notice.sources` reads pvlib's tests as they were on December 22, 2026, apart from the ones that only read files. It finds 1,773 calculated numbers written down as right answers, in 295 places. For 1,519 of them (86%), in 258 places, nothing says where the number came from. Of those, 564 have ten digits or more, so a program printed them.

Most of them are probably right, and this does not say otherwise. It says that a reader cannot tell which were worked out some other way and which were copied from the program. pvlib is open about it where it knows: two of its tests say that their values "were calculated using the new function itself".

To see how far to trust the count, 40 of the places without a source were picked at random and read. Two of them did say where the number came from, in words the tool did not know. It knows them now.

## Limits

- Sixteen errors in one package is a small number.
- The errors are the ones that somebody found.
- The wrong lines are the lines that the fix touched, and a fix can touch lines that were not wrong.
- One person sorted the cases into the three groups, with help from an AI assistant. The reasons are above and in the fixes, so they can be checked.
