# pyet

[pyet](https://github.com/pyet-org/pyet) works out how much water evaporates from the land. Its authors keep an open record of the errors people report, which is what makes it possible to learn from them.

## A correction that was lost

pyet's Penman formula was corrected in release 1.2.2, in December 2022. The next release on PyPI, 1.3.1 in March 2024, lost the correction when the code was rearranged. A factor of 6.43 was gone, and the default settings that had gone with it stayed.

Evaporation at De Bilt in 2018, with default settings, from `penman_by_release.py`:

| Release | Date | Penman, whole year |
|---|---|---|
| 1.0 | May 2021 | 693 mm |
| 1.0.1 | September 2021 | 693 mm |
| 1.1.0 | January 2022 | 694 mm |
| 1.2.1 | November 2022 | 695 mm |
| **1.2.2** | **December 2022** | **917 mm** |
| 1.3.1 | March 2024 | 687 mm |
| 1.4.0 | September 2025 | 687 mm |
| 1.5.0 | May 2026 | 687 mm |

All 41 tests in release 1.3.1 pass. The correction had come without a test of its own, and the one test of the Penman formula sets the two numbers in question by itself, so it never tries what a user gets by default. The error was [reported](https://github.com/pyet-org/pyet/pull/111) on December 23, 2026, by someone checking the formulas against their sources with an AI assistant.

Would the tests of December 2022 have noticed? `penman_2022.py` puts every mistake the tool knows into that formula, as it was then. There are 12, and one is in the 6.43. Ten of them change the answer. No test notices any.

## And today?

pyet has gained a test of this formula since then. It hands in the two numbers itself, so it still never tries the ones that everybody else gets. A second test runs every formula in the package and asks only whether the answer is a table.

`penman_today.py` puts the formula in release 1.5.0 right, adds the eight tests below, and makes 13 mistakes in it, one at a time:

| | pyet's 41 tests | with the eight added |
|---|---|---|
| The tests notice | 8 | 11 |
| A wrong answer passes | 3 | 0 |
| No answer changes | 2 | 2 |

Two of the three wrong answers that pass are the two numbers that were really lost. The third is the share of sunlight that the ground throws back: with 2.3 in place of 0.23 the year comes to 13 mm, and all 41 tests pass.

## Eight tests with a source

`test_against_published.py` works out one autumn day by hand from the published equations, for eight methods that Notice listed. Five of them agree with pyet 1.5.0. The other three fail, for Penman, Kimberly-Penman and FAO-24, because they show errors that are still in that release.

To use them, copy the file into pyet's `tests` folder.
