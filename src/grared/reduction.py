"""From meter readings to free-air and simple Bouguer anomalies. Every value is in mGal.

What it does: runs the corrections in their physical order and keeps each one as a column.
Who calls it: the command line, the study in tools/study.py, and any program that imports grared.
What it returns: a new table; the input table is never changed.

    checked() -> to_mgal() -> + tripod + tide - drift -> observed gravity
              -> - normal gravity + free air -> free-air anomaly -> - slab -> Bouguer anomaly
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# A survey is a table.
import pandas as pd

# The step that depends on the instrument.
from .calibration import to_mgal

# The steps that depend on the place; normal_gravity was importable from here in version 2.0.0.
from .corrections import drift, free_air, normal_gravity, slab, tripod

# Input checks and parameters.
from .survey import READINGS, Survey, checked

# The step that depends on the date.
from .tide import tide_mgal

# The names that other files may import from here.
__all__ = ["Survey", "normal_gravity", "reduce_survey"]


# One function for the whole chain, because the order of the steps is part of the method.
def reduce_survey(data: pd.DataFrame, survey: Survey) -> pd.DataFrame:
    """Return one row per reading with every correction and both anomalies."""
    # Nothing below has to ask whether a cell is valid.
    loop = checked(data, survey)
    # The place of each reading opens the result.
    out = loop[["station", "latitude", "longitude", "altitude_m"]].copy()
    # The Moon follows universal time.
    out["utc"] = loop["local_time"] - pd.Timedelta(hours=survey.utc_offset_hours)
    # The mean of three readings scatters less than one, and the table turns it into mGal.
    out["reading_mgal"] = to_mgal(loop[READINGS].mean(axis=1).to_numpy(), survey.meter, loop["station"].tolist())
    # Down from the tripod to the mark.
    out["tripod_correction"] = tripod(loop["instrument_height_m"].to_numpy())
    # Moon and Sun lift the reading down or up, so their effect is given back.
    out["tide"] = tide_mgal(out["latitude"], out["longitude"], out["altitude_m"], out["utc"])
    # What the meter would read at the mark, without Moon and Sun.
    corrected = out["reading_mgal"] + out["tripod_correction"] + out["tide"]
    # Seconds since the first reading, across midnight if needed.
    elapsed = (out["utc"] - out["utc"].iloc[0]).dt.total_seconds()
    # The straight line between the two base readings.
    out["drift"] = drift(corrected.to_numpy(), elapsed.to_numpy())
    # Readings of a meter that never gets tired.
    relative = corrected - out["drift"]
    # Differences to the base plus the known gravity of the base.
    out["observed_gravity"] = survey.base_gravity_mgal + relative - relative.iloc[0]
    # What a smooth Earth would have at that latitude.
    out["normal_gravity"] = normal_gravity(out["latitude"].to_numpy(), survey.ellipsoid)
    # What climbing took away.
    out["free_air_correction"] = free_air(out["altitude_m"].to_numpy())
    # What is left when height and latitude are gone.
    out["free_air_anomaly"] = out["observed_gravity"] + out["free_air_correction"] - out["normal_gravity"]
    # What the rock under the station added.
    out["bouguer_correction"] = slab(out["altitude_m"].to_numpy(), survey.density)
    # What is left when the rock is gone too: density changes below.
    out["bouguer_anomaly"] = out["free_air_anomaly"] - out["bouguer_correction"]
    # The input stays as it was.
    return out
