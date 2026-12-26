"""Vertical pull of the Moon and the Sun at a place and a moment (Longman, 1959).

What it does: finds where Moon and Sun are, how far, and how much of their pull points up.
Who calls it: reduction.py for each reading; synthetic.py when it invents a reading.
What it returns: the correction to add to a reading, in mGal, between about -0.2 and +0.2.

    UTC -> orbit angles -> zenith angle and distance of each body -> upward pull x Earth response
                                 ^
    latitude, longitude, height -+

Adapted from LongmanTide by John Leeman (MIT License, see THIRD_PARTY_LICENSES.txt), rewritten
for arrays. The symbols follow the paper: I. M. Longman, "Formulas for computing the tidal
accelerations due to the moon and the sun", J. Geophys. Res. 64(12), 1959.
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Whole columns at once.
import numpy as np

# Time arithmetic that knows the calendar.
import pandas as pd

# Accepts lists, arrays and table columns alike.
from numpy.typing import ArrayLike

# The type of a column of numbers.
from .corrections import Column

# Time zero of all orbit formulas in the paper: noon of the last day of 1899, in universal time.
ORIGIN = pd.Timestamp("1899-12-31 12:00")
# Constant of gravitation in cgs units; the paper works in centimetres, grams and seconds.
G = 6.673e-8
# Masses in grams; the Sun is heavier, but the Moon is so near that it pulls twice as much on the tide.
MOON_MASS, SUN_MASS = 7.3537e25, 1.993e33
# The orbit of the Moon is an ellipse, so its distance changes by about five per cent to each side.
MOON_ECCENTRICITY = 0.05490
# Mean motion of the Sun over that of the Moon; it scales how much the Sun disturbs the lunar orbit.
MOTION_RATIO = 0.074804
# Mean distances from the centre of the Earth, in centimetres.
MOON_DISTANCE, SUN_DISTANCE = 3.84402e10, 1.495e13
# Radius of the Earth at the equator, in centimetres.
EARTH_RADIUS = 6.378270e8
# Tilt of the lunar orbit against the path of the Sun, in radians: about five degrees.
MOON_INCLINATION = 0.08979719
# Tilt of the equator against the path of the Sun.
OBLIQUITY = np.radians(23.452)
# The solid Earth also bulges under the pull, which makes the change of gravity about 16 % larger.
LOVE_FACTOR = 1 + 0.612 - 1.5 * 0.303


# One function, in the order of the paper, so that both can be read side by side.
def tide_mgal(latitude: ArrayLike, longitude: ArrayLike, altitude_m: ArrayLike, utc: pd.Series) -> Column:
    """Correction to add to a reading, in mGal. Longitude is positive to the east."""
    # Latitude of the station, lambda in the paper.
    lam = np.radians(np.asarray(latitude, dtype=float))
    # Height in centimetres, because the paper uses cgs units.
    height = np.asarray(altitude_m, dtype=float) * 100
    # Days since time zero, with the fraction of the day.
    elapsed = (utc - ORIGIN).dt.total_seconds().to_numpy() / 86400
    # Centuries of 36,525 days, the unit of the orbit formulas.
    t = elapsed / 36525
    # Hour of the day in universal time; time zero is at noon, hence the half day.
    hour = (elapsed + 0.5) % 1 * 24
    # Short names, as in the paper.
    e, m = MOON_ECCENTRICITY, MOTION_RATIO
    # The formulas below are long, and short names keep them readable.
    sin, cos = np.sin, np.cos

    # Mean longitude of the Moon: one turn in 27.3 days.
    s = 4.72000889397 + 8399.70927456 * t + 3.45575191895e-05 * t**2 + 3.49065850399e-08 * t**3
    # Longitude of the point where the Moon is nearest: one turn in 8.8 years.
    p = 5.83515162814 + 71.0180412089 * t + 0.000180108282532 * t**2 + 1.74532925199e-07 * t**3
    # Mean longitude of the Sun: one turn per year.
    h = 4.88162798259 + 628.331950894 * t + 5.23598775598e-06 * t**2
    # Where the lunar orbit crosses the path of the Sun: one turn backwards in 18.6 years.
    node = 4.52360161181 - 33.757146295 * t + 3.6264063347e-05 * t**2 + 3.39369576777e-08 * t**3

    # Product of the two tilts, one half of the angle formula below.
    level = cos(OBLIQUITY) * cos(MOON_INCLINATION)
    # Tilt of the lunar orbit against the equator; it swings between 18 and 29 degrees.
    tilt = np.arccos(level - sin(OBLIQUITY) * sin(MOON_INCLINATION) * cos(node))
    # Where the lunar orbit crosses the equator, measured along the equator.
    nu = np.arcsin(sin(MOON_INCLINATION) * sin(node) / sin(tilt))
    # The Earth turns 15 degrees per hour, and a place in the east sees the Sun earlier.
    hour_angle = np.radians(15 * (hour - 12) + np.asarray(longitude, dtype=float))
    # Direction in which the station looks, measured from that crossing.
    chi = hour_angle + h - nu
    # Cosine of the arc between the two crossings, alpha in the paper.
    cos_alpha = cos(node) * cos(nu) + sin(node) * sin(nu) * cos(OBLIQUITY)
    # Its sine; both are needed to find the right quadrant.
    sin_alpha = sin(OBLIQUITY) * sin(node) / sin(tilt)
    # The same crossing, measured along the lunar orbit.
    xi = node - 2 * np.arctan(sin_alpha / (1 + cos_alpha))
    # Two terms of the ellipse: the Moon runs faster when it is near.
    ellipse = 2 * e * sin(s - p) + 5 / 4 * e**2 * sin(2 * (s - p))
    # True place of the Moon in its orbit; the last two terms are the pull of the Sun on the Moon.
    moon = s - xi + ellipse + 15 / 4 * m * e * sin(s - 2 * h + p) + 11 / 8 * m**2 * sin(2 * (s - h))

    # Longitude of the point where the Sun is nearest, in early January.
    p1 = 4.90822941839 + 0.0300025492114 * t + 7.85398163397e-06 * t**2 + 5.3329504922e-08 * t**3
    # The orbit of the Earth becomes slowly rounder.
    e1 = 0.01675104 - 0.00004180 * t - 0.000000126 * t**2
    # Direction in which the station looks, measured from the spring point.
    chi1 = hour_angle + h
    # True place of the Sun on its path.
    sun = h + 2 * e1 * sin(h - p1)

    # Moon and Sun share the geometry, so one inner function serves both.
    def zenith(body: Column, angle: Column, inclination: ArrayLike) -> Column:
        """Return the cosine of the angle between the body and the point overhead."""
        # Half of the tilt appears twice.
        half = np.asarray(inclination) / 2
        # The part of the direction that turns with the Earth.
        turning = cos(half) ** 2 * cos(body - angle) + sin(half) ** 2 * cos(body + angle)
        # The part along the axis plus the part that turns.
        return np.asarray(sin(lam) * sin(inclination) * sin(body) + cos(lam) * turning)

    # Height of both bodies in the sky, as cosines.
    cos_moon, cos_sun = zenith(moon, chi, tilt), zenith(sun, chi1, OBLIQUITY)
    # Distance from the centre of the flattened Earth to the station.
    r = np.sqrt(1 / (1 + 0.006738 * sin(lam) ** 2)) * EARTH_RADIUS + height
    # Scale of the distance terms of the Moon, a' in the paper.
    a_moon = 1 / (MOON_DISTANCE * (1 - e**2))
    # The same scale for the Sun.
    a_sun = 1 / (SUN_DISTANCE * (1 - e1**2))
    # Inverse distance of the Moon from the ellipse alone.
    near = 1 / MOON_DISTANCE + a_moon * e * cos(s - p) + a_moon * e**2 * cos(2 * (s - p))
    # The pull of the Sun changes that distance twice a month.
    d_moon = 1 / (near + 15 / 8 * a_moon * m * e * cos(s - 2 * h + p) + a_moon * m**2 * cos(2 * (s - h)))
    # Distance of the Sun, nearest in January.
    d_sun = 1 / (1 / SUN_DISTANCE + a_sun * e1 * cos(h - p1))
    # Main tide of the Moon: strongest when it is overhead or under the feet.
    second = G * MOON_MASS * r / d_moon**3 * (3 * cos_moon**2 - 1)
    # The Moon is near enough for one more term, about fifty times smaller.
    third = 1.5 * (G * MOON_MASS * r**2 / d_moon**4) * (5 * cos_moon**3 - 3 * cos_moon)
    # The Sun is so far away that one term is enough.
    solar = G * SUN_MASS * r / d_sun**3 * (3 * cos_sun**2 - 1)
    # 1 cm/s2 is 1,000 mGal; the bulge of the solid Earth makes the effect larger.
    return np.asarray((second + third + solar) * 1e3 * LOVE_FACTOR)
