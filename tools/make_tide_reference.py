"""Compute the tide in a second, independent way, to judge the Longman formulas.

What it does: takes the places of Moon and Sun from the ephemeris of astropy and applies Newton's law.
Who calls it: a person, once, with the command below; the test suite only reads the result.
What it returns: nothing; it writes tests/data/tide_reference.json.

    uv run --no-project --python 3.12 --with astropy==8.0.3 python tools/make_tide_reference.py

    date -> astropy: vector to Moon and Sun -> pull at the station - pull at the centre of the Earth
         -> part along the plumb line x Earth response -> tide in mGal
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The result is a small table of numbers.
import json

# Paths work the same on all systems.
from pathlib import Path

# Vectors and random places.
import numpy as np

# The library that knows where the Moon is; it is not a dependency of the package.
from astropy import units

# Places of bodies and of stations, seen from the centre of the Earth.
from astropy.coordinates import EarthLocation, get_body

# Time scales, with leap seconds.
from astropy.time import Time

# Tables of the rotation of the Earth.
from astropy.utils import iers

# The tables shipped with astropy are enough, so the script needs no network.
iers.conf.auto_download = False
# A few milliseconds of rotation do not matter for a tide.
iers.conf.iers_degraded_accuracy = "warn"
# Constant of gravitation times mass, in m3/s2: DE405 values, and not the ones of the 1959 paper.
PULL = {"moon": 4.902801e12, "sun": 1.32712440018e20}
# The response of the solid Earth used by the package; the test judges astronomy and geometry.
LOVE_FACTOR = 1 + 0.612 - 1.5 * 0.303
# Enough places to meet every phase of the Moon.
SIZE = 400


# Newton's law, without any series.
def main() -> None:
    """Write the reference file."""
    # One fixed seed, so a second run writes the same places.
    rng = np.random.default_rng(1959)
    # Places and heights over the whole Earth.
    latitude, longitude = rng.uniform(-90, 90, SIZE).round(3), rng.uniform(-180, 180, SIZE).round(3)
    # From the sea to the high Andes.
    altitude = rng.uniform(0, 5000, SIZE).round(1)
    # Whole minutes from 1975 to 2025, where the rotation of the Earth is measured.
    minutes = rng.integers(0, 26_297_280, SIZE)
    # ISO text, as in a survey file.
    utc = np.datetime_as_string(np.datetime64("1975-01-01T00:00") + minutes)
    # The same moments for astropy.
    time = Time(utc, scale="utc")

    # A point at any height over the same place.
    def point(height: np.ndarray) -> np.ndarray:
        """Return the vector from the centre of the Earth to the point, in metres."""
        # The ellipsoid gives the shape of the Earth.
        place = EarthLocation.from_geodetic(longitude * units.deg, latitude * units.deg, height * units.m)
        # The same axes as the vectors to Moon and Sun.
        return np.asarray(place.get_gcrs_posvel(time)[0].xyz.to_value(units.m))

    # The station itself.
    station = point(altitude)
    # A second point one kilometre higher shows where "up" is.
    up = point(altitude + 1000) - station
    # A direction has length one.
    up = up / np.linalg.norm(up, axis=0)
    # Pulls of both bodies add up.
    total = np.zeros(SIZE)
    # The same law for both.
    for body, strength in PULL.items():
        # Vector from the centre of the Earth to the body.
        centre = get_body(body, time, ephemeris="builtin").cartesian.xyz.to_value(units.m)
        # Vector from the station to the body.
        near = centre - station
        # The tide is what is left when the pull on the whole Earth is taken away.
        pull = strength * (near / np.linalg.norm(near, axis=0) ** 3 - centre / np.linalg.norm(centre, axis=0) ** 3)
        # Only the part along the plumb line reaches the meter.
        total += (pull * up).sum(axis=0)
    # m/s2 to mGal, with six decimals.
    tide = (total * 1e5 * LOVE_FACTOR).round(6)
    # Inputs beside outputs, so the test needs no astropy.
    table = {"latitude": latitude, "longitude": longitude, "altitude_m": altitude, "utc": utc, "tide": tide}
    # Lists, because JSON knows no arrays.
    text = json.dumps({name: values.tolist() for name, values in table.items()}, separators=(",", ":"))
    # Beside the frozen numbers of the package.
    target = Path(__file__).resolve().parents[1] / "tests" / "data" / "tide_reference.json"
    # A final newline, as text files should end.
    target.write_text(text + "\n", encoding="utf-8")


# Runs only as a script, never on import.
if __name__ == "__main__":
    # Writes the file and says nothing.
    main()
