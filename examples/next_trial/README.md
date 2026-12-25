# The next trial

The trial on [pvlib](../past_errors) was a first look, because the tool learned from its first two cases. In a fair one the tool is frozen, and the rule for picking errors is published, before anyone has read an error.

Is there enough to pick from? `count_release_notes.py` reads the release notes inside the source packages on PyPI and counts the entries since 2021 that contain the word wrong or incorrect. It prints numbers only, so the entries stay unread.

On December 25, 2026, it found 207 such entries in 17 packages:

| Package | Field | Entries since 2021 | With wrong or incorrect |
|---|---|---|---|
| astropy | astronomy | 1,603 | 39 |
| statsmodels | statistics | 2,439 | 36 |
| photutils | astronomy | 1,254 | 26 |
| sunpy | solar physics | 1,066 | 25 |
| dipy | brain imaging | 2,346 | 21 |
| MDAnalysis | molecular dynamics | 624 | 15 |
| qutip | quantum physics | 817 | 12 |
| obspy | seismology | 343 | 6 |
| plasmapy | plasma physics | 890 | 6 |
| nilearn | brain imaging | 761 | 4 |
| scikit-image | image processing | 1,598 | 4 |
| xarray-spatial | terrain | 1,134 | 4 |
| xclim | climate | 1,386 | 4 |
| lmfit | curve fitting | 179 | 2 |
| specutils | astronomy | 180 | 2 |
| scikit-bio | biology | 343 | 1 |
| pyproj | map projections | 146 | 0 |

Not every such entry is about a calculation. Some will be about a label or a link, and the rule will leave those out.
