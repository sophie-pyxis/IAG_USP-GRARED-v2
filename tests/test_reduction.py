"""Prove that the reduction is right: against published numbers, known physics and hidden truths.

What it does: compares with the first version, and recovers anomalies that were chosen in advance.
Who calls it: pytest, on every push.
What it returns: nothing; a wrong sign, unit or order of steps stops the CI.

    published columns  -> same numbers?          chosen anomaly -> invented readings -> same anomaly?
    survey moved in time or read with more drift -> does only the right column change?
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The type of a function that breaks a survey.
from collections.abc import Callable

# Paths work the same on all systems.
from pathlib import Path

# Array comparison with a clear message.
import numpy as np

# A survey is a table.
import pandas as pd

# Errors, fixtures and lists of cases.
import pytest

# Invents many surveys and looks for one that breaks the rule.
from hypothesis import given

# Ranges of invented numbers.
from hypothesis import strategies as st

# The public API under test.
from grared import Survey, reduce_survey

# The formula and the two constants that the tests compare with known values.
from grared.corrections import BOUGUER, FREE_AIR, normal_gravity

# Runs the physics backwards from a known answer.
from grared.synthetic import PERFECT_METER, synthetic_readings

# The parameters of the example survey.
SURVEY = Survey(meter="965", base_gravity_mgal=978789.852, utc_offset_hours=-3)
# Columns published with the first version of GRARED for the same survey.
FIRST_VERSION = {
    # Output of the calibration table.
    "reading_mgal": [2405.117, 2216.206, 2034.520, 1940.765, 1778.172, 1940.664, 2034.641, 2216.290, 2405.147],
    # Moon and Sun at each station.
    "tide": [-0.045, 0.011, 0.036, 0.048, 0.069, 0.088, 0.099, 0.110, 0.080],
    # Share of the closing error.
    "drift": [0.0, 0.051, 0.063, 0.069, 0.079, 0.090, 0.098, 0.110, 0.155],
    # Gravity without the leading 978, which all nine share.
    "observed_gravity": [789.852, 600.946, 419.275, 325.525, 162.943, 325.442, 419.423, 601.070, 789.852],
}
# The leading part of observed gravity in this region.
LEADING = 978_000


# Each test starts from a fresh table.
@pytest.fixture
def data() -> pd.DataFrame:
    """Return the example survey."""
    # Same reader as the command line.
    return pd.read_csv(Path(__file__).parents[1] / "examples" / "survey.csv")


# The oldest evidence: numbers that were printed before this package existed.
def test_matches_the_first_version(data: pd.DataFrame) -> None:
    """The steps up to observed gravity agree with the first program within 0.0021 mGal."""
    # Today's numbers for the same input.
    result = reduce_survey(data, SURVEY)
    # Column by column, so the message names the step.
    for column, expected in FIRST_VERSION.items():
        # Only gravity had its leading part removed above.
        whole = np.add(expected, LEADING if column == "observed_gravity" else 0)
        # The first program printed three decimals and rounded between steps.
        np.testing.assert_allclose(result[column], whole, atol=0.0021, err_msg=column)


# Two latitudes where the value is defined by the ellipsoid itself.
def test_normal_gravity_at_the_equator_and_the_pole() -> None:
    """The formula gives the published gravity of WGS 84 at both extremes."""
    # Values of the 1984 definition; the sine terms are exactly zero and one here.
    extremes = normal_gravity(np.array([0.0, 90.0]), "WGS84")
    # Published with eight digits.
    np.testing.assert_allclose(extremes, [978032.677, 983218.637], atol=0.01)
    # The three formulas at the latitude of Rio de Janeiro.
    models = [normal_gravity(np.array([-22.9]), name)[0] for name in ("GRS67", "GRS80", "WGS84")]
    # They describe the same planet, so they differ by less than 1 mGal here.
    assert max(models) - min(models) < 1


# The constant of the slab is a product of known numbers.
def test_the_slab_constant_is_two_pi_g() -> None:
    """0.04192 is 2 x pi x G with the G of the 1970s; the G of today gives 0.04194."""
    # 6.672e-11 m3/(kg s2), in mGal per metre and per g/cm3.
    assert 2 * np.pi * 6.672e-11 * 1e8 == pytest.approx(BOUGUER, abs=5e-6)
    # CODATA 2018 moves the fourth digit, which is a doubt noted in decision 0006.
    assert 2 * np.pi * 6.67430e-11 * 1e8 == pytest.approx(0.041936, abs=1e-6)


# Names change on the way back (4 becomes 6), so places are compared and not names.
def test_places_visited_twice_agree(data: pd.DataFrame) -> None:
    """Three places read twice agree within 0.15 mGal, and they are not the base."""
    # The base agrees with itself by construction, so its two rows would prove nothing.
    inner = reduce_survey(data, SURVEY).iloc[1:-1]
    # Difference between the visits of each place.
    spread = inner.groupby(["latitude", "longitude"])["observed_gravity"].agg(["size", np.ptp])
    # Three places have two visits; the summit has one.
    assert sorted(spread["size"]) == [1, 2, 2, 2]
    # The worst pair differs by 0.149 mGal, one hundred times the scatter of the dial.
    assert spread["ptp"].max() == pytest.approx(0.149, abs=0.001)


# A survey can start in the evening, and UTC changes the date even earlier.
def test_a_survey_can_cross_midnight(data: pd.DataFrame) -> None:
    """Drift keeps growing when the date changes."""
    # Eight hours later the loop ends on the next day.
    shifted = data.assign(local_time=pd.to_datetime(data["local_time"]) + pd.Timedelta(hours=8))
    # The drift of each reading.
    drift = reduce_survey(shifted, SURVEY)["drift"]
    # A date that jumps back would break the line.
    assert drift.abs().is_monotonic_increasing


# The loops that no formula can save.
@pytest.mark.parametrize(
    # A mistake and the words that the message must contain.
    ("change", "message"),
    # One pair per rule of decision 0003.
    [
        # The crew did not go back to the base.
        (lambda d: d.iloc[:-1], "base station"),
        # Two rows were exchanged.
        (lambda d: d.iloc[[0, 2, 1, 8]], "time order"),
        # A column has another name.
        (lambda d: d.drop(columns="altitude_m"), "missing columns"),
        # A dial cannot show this value.
        (lambda d: d.assign(reading_1=99999, reading_2=99999, reading_3=99999), "calibration range"),
        # Two readings hold no station.
        (lambda d: d.iloc[[0, 8]], "a loop needs"),
        # All readings carry the time of the first one.
        (lambda d: d.assign(local_time="2017-09-12 09:30"), "same time"),
    ],
)
# One test per pair of the list above.
def test_bad_surveys_are_refused(
    # The example survey, broken inside the test.
    data: pd.DataFrame,
    # The function that breaks it.
    change: Callable[[pd.DataFrame], pd.DataFrame],
    # Words of the message.
    message: str,
) -> None:
    """The message says which rule was broken."""
    # ValueError covers the named error of the package.
    with pytest.raises(ValueError, match=message):
        # No result may come out.
        reduce_survey(change(data), SURVEY)


# The input belongs to the caller.
def test_the_input_table_is_not_changed(data: pd.DataFrame) -> None:
    """Reducing twice gives the same numbers, because nothing was written into the input."""
    # Keep a copy of the input.
    before = data.copy(deep=True)
    # Reduce once and again.
    first, second = reduce_survey(data, SURVEY), reduce_survey(data, SURVEY)
    # The table of the caller is as it was.
    pd.testing.assert_frame_equal(data, before)
    # The same input gives the same output.
    pd.testing.assert_frame_equal(first, second)


# A table cut out of a larger one keeps old row labels, sometimes twice the same.
def test_row_labels_do_not_matter(data: pd.DataFrame) -> None:
    """Position decides, not the label of a row."""
    # Every row has the same label.
    odd = data.set_index(pd.Index([7] * len(data)))
    # The labels stay, the numbers are the same.
    np.testing.assert_array_equal(reduce_survey(odd, SURVEY)["drift"], reduce_survey(data, SURVEY)["drift"])


# Three places are enough for a loop whose answer is known.
def places(latitude: float, longitude: float, altitude: float, start: str = "2017-09-12 06:00") -> pd.DataFrame:
    """Return base, one station and base again, four hours apart."""
    # The first reading of the day.
    first = pd.Timestamp(start)
    # One row per reading.
    return pd.DataFrame(
        # Column by column, base first and last.
        {
            # The name of the base opens and closes the loop.
            "station": ["base", "hill", "base"],
            # Eight hours in total.
            "local_time": [first, first + pd.Timedelta(hours=4), first + pd.Timedelta(hours=8)],
            # Three different tripod heights, so that a forgotten one would be seen.
            "instrument_height_m": [0.25, 0.31, 0.28],
            # The station lies half a degree away from the base.
            "latitude": [latitude, latitude + 0.5, latitude],
            # The base and the station may be on two sides of a meridian.
            "longitude": [longitude, longitude + 0.5, longitude],
            # The base is near the sea.
            "altitude_m": [25.0, altitude, 25.0],
        }
    )


# The strongest test: hide a number, reduce, and find the same number.
@given(
    # From the far south to the far north.
    latitude=st.floats(-80, 80),
    # Around the globe.
    longitude=st.floats(-179, 179),
    # From under sea level to the high Andes.
    altitude=st.floats(-400, 5000),
    # Anomalies on Earth stay inside this range.
    anomaly=st.floats(-300, 300),
    # A worn meter drifts by a tenth of a mGal per hour.
    drift_rate=st.floats(-0.1, 0.1),
    # From ice to heavy rock.
    density=st.floats(0.9, 3.3),
)
# Hypothesis fills the arguments with difficult values.
def test_a_hidden_anomaly_is_found_again(
    # Place of the base, south negative.
    latitude: float,
    # Place of the base, west negative.
    longitude: float,
    # Height of the station.
    altitude: float,
    # The answer that the reduction must find.
    anomaly: float,
    # What the meter does on its own.
    drift_rate: float,
    # Density of the slab.
    density: float,
) -> None:
    """Whatever the place, the hour and the drift, the reduction gives back what was hidden."""
    # A base value that fits the latitude keeps the dial inside its scale.
    base = float(normal_gravity(np.array([latitude]), "WGS84")[0])
    # Clock by longitude, as countries do.
    survey = Survey(PERFECT_METER, base, float(np.clip(round(longitude / 15), -12, 14)), density)
    # Readings of a perfect meter over that anomaly.
    data = synthetic_readings(places(latitude, longitude, altitude), survey, anomaly, drift_rate)
    # The table of the perfect meter gives a warning that is expected here.
    with pytest.warns(UserWarning, match="factor of 1"):
        # Forward and back.
        result = reduce_survey(data, survey)
    # One millionth of a mGal is the rounding of six-digit gravity.
    assert result["bouguer_anomaly"].iloc[1] == pytest.approx(anomaly, abs=1e-6)
    # The line finds the drift that was put in.
    assert result["drift"].iloc[1] == pytest.approx(4 * drift_rate, abs=1e-6)


# Linearity: a slow error that grows with time is exactly what the drift line removes.
@given(rate=st.floats(-0.2, 0.2))
def test_a_steady_drift_changes_nothing_but_the_drift_column(rate: float) -> None:
    """Adding a straight line to the dial leaves gravity where it was."""
    # A perfect loop without drift.
    survey = Survey(PERFECT_METER, 978789.852, -3)
    # The same loop with two different drifts.
    still, tired = (synthetic_readings(places(-22.9, -43.2, 1200), survey, -80, speed) for speed in (0.0, rate))
    # The expected warning of the perfect meter.
    with pytest.warns(UserWarning, match="factor of 1"):
        # Reduce both loops in the same way.
        calm, busy = reduce_survey(still, survey), reduce_survey(tired, survey)
    # The answer does not move.
    np.testing.assert_allclose(busy["observed_gravity"], calm["observed_gravity"], rtol=0, atol=1e-6)


# A constant added to the dial has no meaning for a relative meter.
@given(offset=st.floats(-500, 500))
def test_only_differences_of_readings_matter(offset: float) -> None:
    """Moving all readings by the same amount changes no anomaly."""
    # A perfect loop.
    survey = Survey(PERFECT_METER, 978789.852, -3)
    # Readings in the middle of the scale.
    data = synthetic_readings(places(-22.9, -43.2, 1200), survey, -80)
    # The same readings, all higher or lower.
    moved = data.assign(**{name: data[name] + offset for name in ("reading_1", "reading_2", "reading_3")})
    # The expected warning of the perfect meter.
    with pytest.warns(UserWarning, match="factor of 1"):
        # Reduce both loops in the same way.
        first, second = reduce_survey(data, survey), reduce_survey(moved, survey)
    # The base value sets the level, not the dial.
    np.testing.assert_allclose(second["bouguer_anomaly"], first["bouguer_anomaly"], rtol=0, atol=1e-6)


# Local time and offset describe one moment together.
@given(hours=st.integers(-3, 3))
def test_the_same_moment_in_another_zone_gives_the_same_result(hours: int) -> None:
    """Moving the clock and the offset together changes nothing."""
    # The example survey, read again for each case.
    data = pd.read_csv(Path(__file__).parents[1] / "examples" / "survey.csv")
    # The clock of a neighbouring country.
    moved = data.assign(local_time=pd.to_datetime(data["local_time"]) + pd.Timedelta(hours=hours))
    # Its offset moves by the same hours.
    zone = Survey("965", 978789.852, -3 + hours)
    # Only the tide could notice a mistake here.
    np.testing.assert_array_equal(reduce_survey(moved, zone)["tide"], reduce_survey(data, SURVEY)["tide"])


# A survey moved by a day meets another Moon, and nothing else.
@given(days=st.integers(-4000, 4000))
def test_a_survey_shifted_in_time_changes_only_through_the_tide(days: int) -> None:
    """The change of gravity is the change of the tide, minus what the drift line takes from it."""
    # The example survey, read again for each case.
    data = pd.read_csv(Path(__file__).parents[1] / "examples" / "survey.csv")
    # The same clock on another day.
    later = data.assign(local_time=pd.to_datetime(data["local_time"]) + pd.Timedelta(days=days))
    # Both results, side by side.
    now, then = reduce_survey(data, SURVEY), reduce_survey(later, SURVEY)
    # How much the tide changed at each reading.
    change = (then["tide"] - now["tide"]).to_numpy()
    # Place of each reading in the loop, from 0 to 1.
    part = (now["utc"] - now["utc"][0]) / (now["utc"].iloc[-1] - now["utc"][0])
    # The base readings change too, and the line between them is taken away.
    expected = change - change[0] - (change[-1] - change[0]) * part.to_numpy()
    # Nothing else may depend on the date.
    np.testing.assert_allclose(then["observed_gravity"] - now["observed_gravity"], expected, rtol=0, atol=1e-6)


# The sign of the height terms is the most common error in home-made spreadsheets.
def test_one_metre_of_height_moves_the_anomalies_by_the_known_gradients(data: pd.DataFrame) -> None:
    """+1 m gives +0.3086 mGal in free air and +0.1967 mGal in Bouguer."""
    # The summit typed one metre too high.
    higher = data.assign(altitude_m=data["altitude_m"] + (data["station"] == 5))
    # Row four is the summit, with and without the mistake.
    wrong, right = reduce_survey(higher, SURVEY).iloc[4], reduce_survey(data, SURVEY).iloc[4]
    # The tide also depends on height, but only in the seventh decimal.
    assert wrong["free_air_anomaly"] - right["free_air_anomaly"] == pytest.approx(FREE_AIR, abs=1e-6)
    # The slab takes back 0.1119 mGal of it.
    assert wrong["bouguer_anomaly"] - right["bouguer_anomaly"] == pytest.approx(FREE_AIR - 2.67 * BOUGUER, abs=1e-6)
