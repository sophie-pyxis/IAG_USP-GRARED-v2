"""Vertical tidal acceleration of the Moon and the Sun (Longman, 1959).

Adapted from LongmanTide by John Leeman (MIT License, see THIRD_PARTY_LICENSES.txt), rewritten
for arrays. The symbols follow the paper: I. M. Longman, "Formulas for computing the tidal
accelerations due to the moon and the sun", J. Geophys. Res. 64(12), 1959.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

ORIGIN = pd.Timestamp("1899-12-31 12:00")  # epoch used in the paper
G = 6.673e-8  # cgs units from here on, as in the paper
MOON_MASS, SUN_MASS = 7.3537e25, 1.993e33
MOON_ECCENTRICITY = 0.05490
MOTION_RATIO = 0.074804  # mean motion of the Sun over that of the Moon
MOON_DISTANCE, SUN_DISTANCE = 3.84402e10, 1.495e13
EARTH_RADIUS = 6.378270e8
MOON_INCLINATION = 0.08979719
OBLIQUITY = np.radians(23.452)
LOVE_FACTOR = 1 + 0.612 - 1.5 * 0.303


def tide_mgal(latitude, longitude, altitude_m, utc: pd.Series) -> np.ndarray:
    """Correction to add to a reading, in mGal. Longitude is positive to the east."""
    lam = np.radians(np.asarray(latitude, dtype=float))
    height = np.asarray(altitude_m, dtype=float) * 100
    elapsed = (utc - ORIGIN).dt.total_seconds().to_numpy() / 86400
    t = elapsed / 36525
    hour = (elapsed + 0.5) % 1 * 24
    e, m = MOON_ECCENTRICITY, MOTION_RATIO
    sin, cos = np.sin, np.cos

    s = 4.72000889397 + 8399.70927456 * t + 3.45575191895e-05 * t**2 + 3.49065850399e-08 * t**3
    p = 5.83515162814 + 71.0180412089 * t + 0.000180108282532 * t**2 + 1.74532925199e-07 * t**3
    h = 4.88162798259 + 628.331950894 * t + 5.23598775598e-06 * t**2
    node = 4.52360161181 - 33.757146295 * t + 3.6264063347e-05 * t**2 + 3.39369576777e-08 * t**3

    tilt = np.arccos(
        cos(OBLIQUITY) * cos(MOON_INCLINATION) - sin(OBLIQUITY) * sin(MOON_INCLINATION) * cos(node)
    )
    nu = np.arcsin(sin(MOON_INCLINATION) * sin(node) / sin(tilt))
    hour_angle = np.radians(15 * (hour - 12) + np.asarray(longitude, dtype=float))
    chi = hour_angle + h - nu
    cos_alpha = cos(node) * cos(nu) + sin(node) * sin(nu) * cos(OBLIQUITY)
    sin_alpha = sin(OBLIQUITY) * sin(node) / sin(tilt)
    xi = node - 2 * np.arctan(sin_alpha / (1 + cos_alpha))
    moon = (
        s
        - xi
        + 2 * e * sin(s - p)
        + 5 / 4 * e**2 * sin(2 * (s - p))
        + 15 / 4 * m * e * sin(s - 2 * h + p)
        + 11 / 8 * m**2 * sin(2 * (s - h))
    )

    p1 = 4.90822941839 + 0.0300025492114 * t + 7.85398163397e-06 * t**2 + 5.3329504922e-08 * t**3
    e1 = 0.01675104 - 0.00004180 * t - 0.000000126 * t**2
    chi1 = hour_angle + h
    sun = h + 2 * e1 * sin(h - p1)

    def zenith(body, angle, inclination):
        return sin(lam) * sin(inclination) * sin(body) + cos(lam) * (
            cos(inclination / 2) ** 2 * cos(body - angle)
            + sin(inclination / 2) ** 2 * cos(body + angle)
        )

    cos_moon, cos_sun = zenith(moon, chi, tilt), zenith(sun, chi1, OBLIQUITY)
    r = np.sqrt(1 / (1 + 0.006738 * sin(lam) ** 2)) * EARTH_RADIUS + height
    a_moon = 1 / (MOON_DISTANCE * (1 - e**2))
    a_sun = 1 / (SUN_DISTANCE * (1 - e1**2))
    d_moon = 1 / (
        1 / MOON_DISTANCE
        + a_moon * e * cos(s - p)
        + a_moon * e**2 * cos(2 * (s - p))
        + 15 / 8 * a_moon * m * e * cos(s - 2 * h + p)
        + a_moon * m**2 * cos(2 * (s - h))
    )
    d_sun = 1 / (1 / SUN_DISTANCE + a_sun * e1 * cos(h - p1))
    g_moon = G * MOON_MASS * r / d_moon**3 * (3 * cos_moon**2 - 1) + 1.5 * (
        G * MOON_MASS * r**2 / d_moon**4
    ) * (5 * cos_moon**3 - 3 * cos_moon)
    g_sun = G * SUN_MASS * r / d_sun**3 * (3 * cos_sun**2 - 1)
    return (g_moon + g_sun) * 1e3 * LOVE_FACTOR
