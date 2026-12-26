"""Prove that the error budget says what really happens when an input is wrong.

What it does: moves each input a little, reduces again, and compares with the slope in the budget.
Who calls it: pytest, on every push.
What it returns: nothing; a wrong slope or a forgotten source stops the CI.

    input + small step -> reduce_survey -> change of the anomaly  == share in uncertainty_budget?
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Changes one parameter of a frozen record.
from dataclasses import replace

# Paths work the same on all systems.
from pathlib import Path

# Sums of squares over the three moments.
import numpy as np

# A survey is a table.
import pandas as pd

# Comparison with a tolerance.
import pytest

# The public API under test.
from grared import Sigma, Survey, reading_sigma, reduce_survey, uncertainty_budget

# Every warning here is the expected one of the perfect meter.
pytestmark = pytest.mark.filterwarnings("ignore::grared.SurveyWarning")
# Meter 915 has a factor of 1, so a step on the dial is a step in mGal.
SURVEY = Survey("915", 978789.852, -3)
# The example survey on that meter.
DATA = pd.read_csv(Path(__file__).parents[1] / "examples" / "survey.csv")
# The three columns of the dial.
DIAL = ["reading_1", "reading_2", "reading_3"]
# The summit, half way through the loop.
ROW = 4
# One unit for every sigma, so that a share of the budget is a slope.
UNIT = Sigma(1, 1, 1, 1, 1, 1, 1, 1)


# The anomaly after a change of the table or of the parameters.
def anomaly(data: pd.DataFrame, survey: Survey = SURVEY) -> float:
    """Return the Bouguer anomaly at the summit."""
    # The whole reduction, and not a copy of its formula.
    return float(reduce_survey(data, survey)["bouguer_anomaly"].iloc[ROW])


# Inputs that are measured once per reading count at the station and at both ends of the loop.
@pytest.mark.parametrize(
    # Columns to move, size of the step and name of the source in the budget.
    ("columns", "step", "source"),
    # Two sources share the same rule.
    [(DIAL, 0.01, "reading"), (["instrument_height_m"], 0.01, "instrument_height")],
)
# One test per source of the list above.
def test_an_error_of_one_reading_counts_at_three_moments(columns: list[str], step: float, source: str) -> None:
    """The square root of the three squared slopes is the share in the budget."""
    # Slopes of the anomaly for an error in the first, the middle and the last reading.
    slopes: list[float] = []
    # Errors of different readings are independent, so each one is moved alone.
    for row in range(len(DATA)):
        # A step in one row only.
        moved = DATA.assign(**{name: DATA[name] + step * (DATA.index == row) for name in columns})
        # Change of the answer per unit of error.
        slopes.append((anomaly(moved) - anomaly(DATA)) / step)
    # Independent errors add up as squares.
    measured = float(np.sqrt(np.sum(np.square(slopes))))
    # The budget with sigma one is the same number.
    assert uncertainty_budget(DATA, SURVEY, UNIT)[source].iloc[ROW] == pytest.approx(measured, rel=1e-6)


# Inputs that act once, at the station or in the parameters.
def test_each_single_input_has_the_slope_of_the_budget() -> None:
    """Height, latitude, density, base value and scale move the anomaly as the budget says."""
    # The budget with sigma one for every source.
    budget = uncertainty_budget(DATA, SURVEY, UNIT).iloc[ROW]
    # The answer without any change.
    start = anomaly(DATA)
    # True only at the summit.
    here = DATA.index == ROW
    # Change of the answer per unit, for each source.
    slopes = {
        # One metre higher.
        "altitude_bouguer": anomaly(DATA.assign(altitude_m=DATA["altitude_m"] + here)) - start,
        # A thousandth of a degree to the north; the slope is almost constant there.
        "latitude": (anomaly(DATA.assign(latitude=DATA["latitude"] + 1e-3 * here)) - start) / 1e-3,
        # A tenth more density.
        "density": (anomaly(DATA, replace(SURVEY, density=2.77)) - start) / 0.1,
        # One mGal more at the base.
        "base": anomaly(DATA, replace(SURVEY, base_gravity_mgal=978790.852)) - start,
        # All readings one thousandth larger, as with a wrong factor.
        "calibration": (anomaly(DATA.assign(**{name: DATA[name] * 1.001 for name in DIAL})) - start) / 0.001,
    }
    # Compare each source by name.
    for source, slope in slopes.items():
        # The sign does not matter for an uncertainty; latitude is slightly curved.
        assert budget[source] == pytest.approx(abs(slope), rel=1e-3), source


# The total is what people quote, so it is checked by hand once.
def test_the_total_is_the_root_of_the_sum_of_squares() -> None:
    """No source is counted twice or forgotten."""
    # The default sigmas.
    budget = uncertainty_budget(DATA, SURVEY).iloc[ROW]
    # Every source of the Bouguer anomaly.
    names = ["reading", "calibration", "tide", "instrument_height", "base", "latitude", "altitude_bouguer", "density"]
    # Pythagoras in eight dimensions.
    assert budget["total_bouguer"] == pytest.approx(np.sqrt((budget[names].astype(float) ** 2).sum()))


# The base is the reference of the survey.
def test_the_reading_error_of_the_base_cancels() -> None:
    """Observed gravity at the base is the given value, whatever the dial shows."""
    # Share of the readings in every row.
    share = uncertainty_budget(DATA, SURVEY)["reading"]
    # First and last row are the base.
    assert share.iloc[0] == share.iloc[-1] == 0


# The scatter must be found again when it is known.
def test_the_scatter_of_the_readings_is_found_from_repeated_places() -> None:
    """Two hundred invented surveys give back the noise that was put in."""
    # One seed, so the test always sees the same noise.
    rng = np.random.default_rng(7)
    # Noise of one reading, in mGal.
    noise = 0.05
    # Real differences between the visits are taken away, so that only the noise is left.
    clean = reduce_survey(DATA, SURVEY)["observed_gravity"]
    # One estimate per survey.
    found: list[float] = []
    # Three pairs per survey say little, so many surveys are averaged.
    for _ in range(200):
        # The same error on the three readings of a station, as after a jump in the car.
        shift = rng.normal(0, noise, len(DATA))
        # The survey with noise.
        noisy = reduce_survey(DATA.assign(**{name: DATA[name] + shift for name in DIAL}), SURVEY)
        # The function sees a survey of a perfectly quiet meter plus noise.
        estimate, pairs = reading_sigma(noisy.assign(observed_gravity=noisy["observed_gravity"] - clean))
        # Three places are visited twice.
        assert pairs == 3
        # Variances can be averaged, standard deviations cannot.
        found.append(estimate**2)
    # Six hundred pairs leave about three per cent of chance.
    assert np.sqrt(np.mean(found)) == pytest.approx(noise, rel=0.1)


# Zero would look like a perfect meter.
def test_without_repeated_places_there_is_no_estimate() -> None:
    """The scatter is "not a number" and not zero."""
    # Base, one station, base.
    sigma, pairs = reading_sigma(reduce_survey(DATA.iloc[[0, 4, 8]], SURVEY))
    # No pair, no number.
    assert np.isnan(sigma) and pairs == 0
