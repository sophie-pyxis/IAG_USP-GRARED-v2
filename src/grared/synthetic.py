"""Invent the readings of a survey whose answer is known, to test the reduction against the truth.

What it does: runs the physics backwards, from a chosen anomaly to the dial of a perfect meter.
Who calls it: the property tests, the study in tools/study.py and the check of the simulator.
What it returns: a table that reduce_survey() accepts, with exact and not rounded readings.

    chosen anomaly + place + time -> gravity at the mark -> - tripod - tide + drift -> dial
                                                                                        |
    the same anomaly again  <-------------------------- reduce_survey() <---------------+
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# A survey is a table.
import pandas as pd

# The same constants as the reduction, or the round trip could not close.
from .corrections import free_air, normal_gravity, slab, tripod

# The three reading columns and the parameters.
from .survey import READINGS, Survey

# The same tide as the reduction; its own proof is an independent ephemeris, see tests/test_tide.py.
from .tide import tide_mgal

# The only meter whose table has a factor of 1, so that its counter is already in mGal.
PERFECT_METER = "915"
# The dial at the base; the middle of the scale leaves room for mountains and for the poles.
DIAL_AT_BASE = 3500.0


# Useful outside the tests too, for example to plan a survey or to teach one.
def synthetic_readings(places: pd.DataFrame, survey: Survey, anomaly: float, drift_rate: float = 0.0) -> pd.DataFrame:
    """Return the places with three equal readings that hide the given Bouguer anomaly; drift in mGal per hour."""
    # Heights are used in three steps.
    altitude = places["altitude_m"].to_numpy(dtype=float)
    # Times with their calendar.
    local = pd.to_datetime(places["local_time"])
    # The Moon follows universal time.
    utc = local - pd.Timedelta(hours=survey.utc_offset_hours)
    # Smooth Earth, minus the climb, plus the rock, plus what we want to find.
    normal = normal_gravity(places["latitude"].to_numpy(dtype=float), survey.ellipsoid)
    # Gravity at each mark, in the order in which nature adds it up.
    ground = normal - free_air(altitude) + slab(altitude, survey.density) + anomaly
    # The known value of the base wins over the invented one, as in a real survey.
    ground[[0, -1]] = survey.base_gravity_mgal
    # On the tripod gravity is lower, and Moon and Sun change it again.
    seen = ground - tripod(places["instrument_height_m"].to_numpy(dtype=float))
    # The correction is added in the reduction, so it is taken away here.
    seen = seen - tide_mgal(places["latitude"], places["longitude"], altitude, utc)
    # Hours since the first reading.
    hours = (local - local.iloc[0]).dt.total_seconds().to_numpy() / 3600
    # A relative meter shows only differences, plus its own drift.
    dial = DIAL_AT_BASE + seen - survey.base_gravity_mgal + drift_rate * hours
    # A perfect operator reads the same value three times.
    return places.assign(**dict.fromkeys(READINGS, dial))
