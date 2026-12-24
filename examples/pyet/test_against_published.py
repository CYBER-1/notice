"""One autumn day, worked by hand from the published equations.

Notice listed these methods of pyet 1.5.0 as ones where a wrong answer would pass. Each
expected value below comes from the equation as its source prints it, in plain Python that
uses nothing from pyet. The weather is made up: 14 °C on average, 9 to 19 °C, a 3 m/s wind,
12 MJ of sun and 65% humidity, on October 15 at 51.6° north and 120 m above the sea.
"""

from math import acos, cos, degrees, exp, pi, sin, tan

import pandas as pd
import pytest

import pyet

DAY = pd.DatetimeIndex(["2001-10-15"])
NUMBER = 288  # of the year
MEAN, HIGH, LOW, WIND, SUN, HUMIDITY, HEIGHT, LATITUDE = 14.0, 19.0, 9.0, 3.0, 12.0, 65.0, 120.0, 0.9


def vapour(celsius):
    return 0.6108 * exp(17.27 * celsius / (celsius + 237.3))


# Shared quantities, from FAO Irrigation and Drainage Paper 56, chapter 3.
latent = 2.501 - 0.002361 * MEAN
gamma = 0.000665 * 101.3 * ((293 - 0.0065 * HEIGHT) / 293) ** 5.26
delta = 4098 * vapour(MEAN) / (MEAN + 237.3) ** 2
full = (vapour(HIGH) + vapour(LOW)) / 2
actual = HUMIDITY / 100 * full
declination = 0.409 * sin(2 * pi / 365 * NUMBER - 1.39)
sunset = acos(-tan(LATITUDE) * tan(declination))
daylight = 24 / pi * sunset
above_air = (24 * 60 / pi * 0.0820 * (1 + 0.033 * cos(2 * pi / 365 * NUMBER))
             * (sunset * sin(LATITUDE) * sin(declination) + cos(LATITUDE) * cos(declination) * sin(sunset)))
clear = (0.75 + 2e-5 * HEIGHT) * above_air
lost = (4.903e-9 * ((HIGH + 273.16) ** 4 + (LOW + 273.16) ** 4) / 2
        * (0.34 - 0.14 * actual ** 0.5) * (1.35 * SUN / clear - 0.35))
net = 0.77 * SUN - lost


@pytest.fixture(scope="module")
def given():
    def day(value):
        return pd.Series([value], index=DAY)

    return pyet.calculate_all(day(MEAN), day(WIND), day(SUN), HEIGHT, LATITUDE,
                              day(HIGH), day(LOW), day(HUMIDITY)).iloc[0]


def test_penman(given):
    # ASCE (2005), appendix B, equation B.17, with Penman's 1963 wind function.
    wind = 6.43 * (1 + 0.537 * WIND)
    assert given["Penman"] == pytest.approx(
        (delta * net + gamma * wind * (full - actual)) / (latent * (delta + gamma)), rel=0.01)


def test_kimberly_penman(given):
    # Wright (1982), as in ASCE (2005), appendix B, equations B.17 to B.19, and the AgriMet manual.
    a = 0.4 + 1.4 * exp(-(((NUMBER - 173) / 58) ** 2))
    b = 0.605 + 0.345 * exp(-(((NUMBER - 243) / 80) ** 2))
    assert given["Kimberly-Penman"] == pytest.approx(
        (delta * net + gamma * 6.43 * (a + b * WIND) * (full - actual)) / (latent * (delta + gamma)), rel=0.01)


def test_thom_oliver(given):
    # The form printed in pyet's own manual, after Oudin and others (2005), with a grass surface as in FAO-56.
    assert given["Thom-Oliver"] == pytest.approx(
        (delta * net + 2.5 * gamma * (full - actual) * 2.6 * (1 + 0.536 * WIND))
        / (latent * (delta + gamma * (1 + 70 / (208 / WIND)))), rel=0.01)


def test_fao_24(given):
    # Xu and Singh (2000), equations 11 and 12.
    factor = (1.066 - 0.0013 * HUMIDITY + 0.045 * WIND - 0.0002 * HUMIDITY * WIND
              - 0.0000315 * HUMIDITY ** 2 - 0.0011 * WIND ** 2)
    assert given["FAO-24"] == pytest.approx(factor * delta / (delta + gamma) * SUN / latent - 0.3, rel=0.01)


def test_oudin(given):
    # Oudin and others (2005), equation 3.
    assert given["Oudin"] == pytest.approx(above_air / latent * (MEAN + 5) / 100, rel=0.01)


def test_hamon(given):
    # Xu and Singh (2001), with 0.55 inches turned into millimetres.
    assert given["Hamon"] == pytest.approx(
        0.55 * 25.4 * (daylight / 12) ** 2 * 4.95 * exp(0.062 * MEAN) / 100, rel=0.01)


def test_linacre(given):
    # Linacre (1977), with his estimate of the dew point.
    dew = 0.52 * LOW + 0.6 * HIGH - 0.009 * HIGH ** 2 - 2
    assert given["Linacre"] == pytest.approx(
        (500 * (MEAN + 0.006 * HEIGHT) / (100 - degrees(LATITUDE)) + 15 * (MEAN - dew)) / (80 - MEAN), rel=0.01)


def test_haude(given):
    # Haude (1955). The October coefficient, 0.29, is the one in pyet's own table, so this checks the rest.
    assert given["Haude"] == pytest.approx(0.29 * 10 * vapour(HIGH) * (1 - HUMIDITY / 100), rel=0.01)
