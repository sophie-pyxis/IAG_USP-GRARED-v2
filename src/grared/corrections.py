"""The physics of the reduction: one short function per effect that is not rock.

What it does: turns height, latitude and time into gravity, in mGal, on whole columns at once.
Who calls it: reduction.py in the order of the diagram, and uncertainty.py for its slopes.
What it returns: arrays of the same length as the input; nothing is read, stored or printed.

    reading + tripod + tide - drift = gravity at the mark
    gravity - normal gravity + free air = free-air anomaly        (height and latitude removed)
    free-air anomaly - slab = simple Bouguer anomaly              (rock under the station removed)
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Sines, square roots and whole columns.
import numpy as np

# The exact type of a column of numbers.
from numpy.typing import NDArray

# One name for "a column of numbers" keeps the signatures short.
type Column = NDArray[np.float64]

# Gravity falls by this many mGal per metre of height, because the centre of the Earth is farther away.
FREE_AIR = 0.308596
# Pull of an endless flat slab, in mGal per metre and per g/cm3: 2 x pi x G, with G = 6.672e-11.
BOUGUER = 0.04192
# The formulas on offer; the names are the public ones.
ELLIPSOIDS = ("GRS67", "GRS80", "WGS84")


# The meter stands on a tripod, a little farther from the Earth than the mark.
def tripod(height_m: Column) -> Column:
    """Return what to add so that the reading belongs to the mark on the ground."""
    # Lower down gravity is stronger, so the sign is plus.
    return FREE_AIR * height_m


# The spring of the meter gets tired, so the same place reads differently in the evening.
def drift(corrected: Column, elapsed: Column) -> Column:
    """Return the share of the closing error that belongs to each moment of the loop."""
    # The base did not change its gravity, so any difference between its two readings is drift.
    closing_error = corrected[-1] - corrected[0]
    # A straight line is all that two base readings can support.
    return np.asarray(closing_error * elapsed / elapsed[-1])


# The Earth is wider at the equator and it spins, so latitude alone changes gravity by 5,200 mGal.
def normal_gravity(latitude: Column, ellipsoid: str) -> Column:
    """Return the gravity of a smooth ellipsoid without mountains, at height zero."""
    # Trigonometry works in radians.
    lat = np.radians(latitude)
    # The two terms that all three formulas are built from.
    s, s2 = np.sin(lat) ** 2, np.sin(2 * lat) ** 2
    # The formula of 1967, still found in older maps.
    if ellipsoid == "GRS67":
        # Series with two terms.
        return np.asarray(978031.8 * (1 + 0.0053024 * s - 0.0000059 * s2))
    # The formula of 1980.
    if ellipsoid == "GRS80":
        # Same shape with newer constants.
        return np.asarray(978032.7 * (1 + 0.0053024 * s - 0.0000058 * s2))
    # The closed formula with the constants of the first WGS84; see decision 0006.
    if ellipsoid == "WGS84":
        # No series, so no terms are left out.
        return np.asarray(978032.67714 * (1 + 0.00193185138639 * s) / np.sqrt(1 - 0.00669437999013 * s))
    # A typing error must not fall back to a default.
    raise ValueError(f"unknown ellipsoid '{ellipsoid}': use {', '.join(ELLIPSOIDS)}")


# Normal gravity is given at height zero, but the station is on a hill.
def free_air(altitude_m: Column) -> Column:
    """Return the gravity lost by climbing, as if there were only air below."""
    # Added back, so that all stations can be compared at height zero.
    return FREE_AIR * altitude_m


# Under a station on a hill there is rock and not air, and rock pulls down.
def slab(altitude_m: Column, density: float) -> Column:
    """Return the pull of a flat, endless slab between height zero and the station."""
    # The real hill has slopes; the missing part is the terrain correction, which is not done here.
    return BOUGUER * density * altitude_m
