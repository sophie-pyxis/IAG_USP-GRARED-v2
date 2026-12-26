"""Judge the tide with a source that shares no line with it: an ephemeris and Newton's law.

What it does: compares 400 places and dates with values computed through astropy.
Who calls it: pytest, on every push; tools/make_tide_reference.py made the values once.
What it returns: nothing; a wrong sign, time scale or longitude convention stops the CI.

    tide_reference.json (astropy) --+--> difference under 0.005 mGal?
    tide_mgal() (Longman, 1959)   --+--> and clearly worse with a wrong clock?
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The reference is a small JSON file.
import json

# Paths work the same on all systems.
from pathlib import Path

# Differences over whole columns.
import numpy as np

# Turns text into real timestamps.
import pandas as pd

# One test per kind of mistake.
import pytest

# The type of a column of numbers.
from grared.corrections import Column

# The function under test.
from grared.tide import tide_mgal

# Read once; both tests use it.
REFERENCE = json.loads((Path(__file__).parent / "data" / "tide_reference.json").read_text(encoding="utf-8"))


# The tide with an optional mistake in clock or longitude.
def error(hours: float = 0.0, east: int = 1) -> Column:
    """Return Longman minus astropy at every reference point, in mGal."""
    # A wrong offset moves all times.
    utc = pd.Series(pd.to_datetime(REFERENCE["utc"])) + pd.Timedelta(hours=hours)
    # The paper counts longitude to the west, so a sign error is easy to make.
    longitude = east * np.array(REFERENCE["longitude"])
    # Difference at each point.
    now = tide_mgal(REFERENCE["latitude"], longitude, REFERENCE["altitude_m"], utc)
    # Zero everywhere would mean that both sources are the same.
    return np.asarray(now - np.array(REFERENCE["tide"]))


# The main proof of tide.py.
def test_the_tide_agrees_with_an_independent_ephemeris() -> None:
    """Typical difference under 0.001 mGal and never above 0.005 mGal."""
    # Correct clock and longitude.
    difference = error()
    # Root mean square, the typical size.
    assert np.sqrt(np.mean(difference**2)) < 0.001
    # The largest one is still under the finest division of the dial.
    assert np.abs(difference).max() < 0.005


# A test that cannot fail proves nothing, so the same measure must see real mistakes.
@pytest.mark.parametrize("mistake", [{"hours": 3.0}, {"hours": -6.0}, {"east": -1}], ids=str)
def test_a_wrong_clock_or_longitude_would_be_seen(mistake: dict[str, int]) -> None:
    """A mistake makes the typical difference more than twenty times larger."""
    # The same measure as above, with one mistake.
    assert np.sqrt(np.mean(error(**mistake) ** 2)) > 0.02


# The height of the Moon decides the sign, and the sign is where programs differ.
def test_the_correction_is_positive_under_the_moon() -> None:
    """With the Moon overhead gravity is weaker, so something must be added."""
    # Total solar eclipse of 2 July 2019: Sun and Moon stood in one line with the Earth.
    eclipse = pd.Series([pd.Timestamp("2019-07-02 17:00")])
    # At 17:00 UTC that line passed over 20 degrees north and 75 degrees west, near Cuba.
    assert tide_mgal([20.0], [-75.0], [0.0], eclipse)[0] > 0.1
