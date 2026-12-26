"""How far each anomaly may be off, and which input is to blame.

What it does: sends the uncertainty of each input through the slopes of the reduction formula.
Who calls it: the command line with --explain, the study in tools/study.py, and users.
What it returns: one row per reading, one column per source, and the two totals, in mGal.

    sigma of an input x slope of the anomaly = share of that input
    total = square root of the sum of squared shares        (law of propagation, GUM, JCGM 100:2008)

The base is read twice and the drift line goes through both readings, so at a moment f of the loop
(0 at the start, 1 at the end)  gravity = base + c - (1 - f) x c_first - f x c_last.
Every error in c therefore counts three times: at the station and at both ends of the loop.
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The inputs are a fixed record.
from dataclasses import dataclass

# Whole columns at once.
import numpy as np

# The budget is a table, like the result.
import pandas as pd

# The slopes come from the same constants as the corrections.
from .corrections import BOUGUER, FREE_AIR, Column, normal_gravity

# The budget needs the result of the reduction.
from .reduction import reduce_survey

# The parameters of the survey.
from .survey import Survey

# Half a step for the numerical slope of normal gravity, in degrees: about eleven metres.
HALF_STEP = 1e-4
# Two visits belong to one place when latitude and longitude agree in four decimals, about eleven metres.
PLACE_DIGITS = 4


# These are assumptions, not measurements: a survey should replace them with its own values.
@dataclass(frozen=True)
class Sigma:
    """Standard uncertainty (one sigma) of each input."""

    # Mean of three readings, including jumps during transport; reading_sigma() measures it.
    reading_mgal: float = 0.05
    # Relative error of the calibration factor: 0.1 mGal on a difference of 1,000 mGal.
    scale: float = 1e-4
    # Tide model against reality, with ocean tides near the coast.
    tide_mgal: float = 0.005
    # A ruler between the mark and the meter.
    instrument_height_m: float = 0.002
    # Satellite positioning with correction; a hand-held receiver is ten times worse.
    altitude_m: float = 0.5
    # About eleven metres on the ground.
    latitude_deg: float = 1e-4
    # Spread of common crustal rock around 2.67 g/cm3.
    density: float = 0.1
    # Absolute gravity at the base.
    base_mgal: float = 0.03


# Position in the loop decides how much each end of the drift line counts.
def _fraction(result: pd.DataFrame) -> Column:
    """Return 0 at the first reading, 1 at the last one, and the share of time between."""
    # Seconds since the start.
    elapsed = (result["utc"] - result["utc"].iloc[0]).dt.total_seconds().to_numpy()
    # As a share of the whole loop.
    return np.asarray(elapsed / elapsed[-1])


# The three errors are independent, so their squares add up.
def _leverage(f: Column) -> Column:
    """Return how many times one sigma of a single reading counts at each moment of the loop."""
    # Station, first base reading and last base reading.
    total = np.sqrt(1 + (1 - f) ** 2 + f**2)
    # The base is the reference, so its own reading error cancels.
    total[[0, -1]] = 0.0
    # Between 1.22 in the middle of the loop and 1.41 near its ends.
    return np.asarray(total)


# The public function: from sigmas of the inputs to sigmas of the anomalies.
def uncertainty_budget(data: pd.DataFrame, survey: Survey, sigma: Sigma | None = None) -> pd.DataFrame:
    """Return the share of each source and the totals, in mGal, one sigma."""
    # The defaults are good enough to rank the sources.
    given = sigma or Sigma()
    # Every slope is taken at the reduced survey.
    result = reduce_survey(data, survey)
    # Place in the loop and weight of a reading error.
    f = _fraction(result)
    # How often an error of a single reading counts.
    weight = _leverage(f)
    # Calibrated readings of all moments.
    reading = result["reading_mgal"].to_numpy()
    # The scale acts on the difference to the drift line and not on the reading itself.
    span = np.abs(reading - (1 - f) * reading[0] - f * reading[-1])
    # Two latitudes around the station give the slope of normal gravity.
    latitude = result["latitude"].to_numpy()
    # mGal per degree, largest at 45 degrees and zero at the equator.
    slope = (
        # One small step to the north.
        normal_gravity(latitude + HALF_STEP, survey.ellipsoid)
        # One small step to the south.
        - normal_gravity(latitude - HALF_STEP, survey.ellipsoid)
        # Divided by the distance between the two.
    ) / (2 * HALF_STEP)
    # Stations keep the names of the input.
    budget = result[["station"]].copy()
    # Scatter of the readings, at the station and at both base readings.
    budget["reading"] = weight * given.reading_mgal
    # Grows with the gravity difference to the base.
    budget["calibration"] = span * given.scale
    # The same three moments as the readings.
    budget["tide"] = weight * given.tide_mgal
    # The tripod is measured at each reading.
    budget["instrument_height"] = weight * FREE_AIR * given.instrument_height_m
    # A known base value with an error moves all stations together.
    budget["base"] = given.base_mgal
    # Two latitudes give the slope of the smooth Earth.
    budget["latitude"] = np.abs(slope) * given.latitude_deg
    # Everything above enters both anomalies.
    shared = (budget.drop(columns="station") ** 2).sum(axis=1)
    # For the free-air anomaly a wrong height counts with the full gradient.
    budget["altitude_free_air"] = FREE_AIR * given.altitude_m
    # In the Bouguer anomaly the slab takes back about a third of it.
    budget["altitude_bouguer"] = abs(FREE_AIR - BOUGUER * survey.density) * given.altitude_m
    # A wrong density counts more on a high station, and nothing at height zero.
    budget["density"] = BOUGUER * np.abs(result["altitude_m"].to_numpy()) * given.density
    # Free air knows nothing about density.
    budget["total_free_air"] = np.sqrt(shared + budget["altitude_free_air"] ** 2)
    # Bouguer has the smaller height term and the density term.
    budget["total_bouguer"] = np.sqrt(shared + budget["altitude_bouguer"] ** 2 + budget["density"] ** 2)
    # Same order of rows as the survey.
    return budget


# A station that is visited twice tells how good the readings really are.
def reading_sigma(result: pd.DataFrame) -> tuple[float, int]:
    """Return the standard uncertainty of one reading, seen at places visited twice, and the number of pairs."""
    # Position in the loop of every reading.
    f = _fraction(result)
    # Base readings agree by construction, so the first and the last row say nothing.
    inner = result.iloc[1:-1].assign(f=f[1:-1])
    # One normalised square per pair of visits.
    squares: list[float] = []
    # Places and not names, because a crew often gives a new name on the way back.
    place = [inner["latitude"].round(PLACE_DIGITS), inner["longitude"].round(PLACE_DIGITS)]
    # All visits to one place, in time order.
    for _, visits in inner.groupby(place, sort=False):
        # Neighbours in time form the pairs.
        change = visits[["observed_gravity", "f"]].diff().dropna()
        # Two station readings, plus the part of the drift line between them.
        weight = 2 + 2 * change["f"] ** 2
        # Each pair estimates the same variance.
        squares.extend((change["observed_gravity"] ** 2 / weight).tolist())
    # Without repeated stations there is no estimate, and zero would be a lie.
    if not squares:
        # Not a number spreads into any budget that uses it by mistake.
        return float("nan"), 0
    # The mean of the squares, back in mGal.
    return float(np.sqrt(np.mean(squares))), len(squares)
