"""Prove that a wrong input is refused with its line, instead of turning into a wrong map.

What it does: breaks the example survey in one way per test and reads the message.
Who calls it: pytest, on every push.
What it returns: nothing; an accepted mistake or a message without its line stops the CI.

    good survey -> one mistake -> reduce_survey -> refused, with line and reason
                                              +-> or warned, when the input may still be right
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The type of a function that breaks a survey.
from collections.abc import Callable

# Paths work the same on all systems.
from pathlib import Path

# Parameters mix text and numbers, so their type is open.
from typing import Any

# Gives the special values "not a number" and infinity.
import numpy as np

# A survey is a table.
import pandas as pd

# Runs one test per mistake.
import pytest

# Only public names, so these tests also ran on version 2.0.0, where they failed.
from grared import Survey, reduce_survey

# The nine readings of the README.
EXAMPLE = Path(__file__).parents[1] / "examples" / "survey.csv"
# The parameters of the README.
GOOD: dict[str, Any] = {"meter": "965", "base_gravity_mgal": 978789.852, "utc_offset_hours": -3.0}
# A mistake takes a good table and returns a bad one.
type Mistake = Callable[[pd.DataFrame], pd.DataFrame]


# Each test starts from a fresh table, so one mistake cannot leak into the next test.
@pytest.fixture
def data() -> pd.DataFrame:
    """Return the example survey."""
    # Same reader as the command line.
    return pd.read_csv(EXAMPLE)


# Most mistakes sit in one cell, so one helper writes them.
def cell(column: str, row: int, value: object) -> Mistake:
    """Return a mistake that replaces one cell."""

    # The inner function waits for the table.
    def change(table: pd.DataFrame) -> pd.DataFrame:
        """Return the table with the wrong cell."""
        # A plain list accepts text and numbers side by side, as a CSV with a typing error does.
        values = table[column].tolist()
        # Position, not label, so the test says which row it means.
        values[row] = value
        # The table with one wrong cell.
        return table.assign(**{column: values})

    # Hand the mistake to the test.
    return change


# Row 0 of the table is line 2 of the file, because line 1 holds the column names.
@pytest.mark.parametrize(
    # A mistake and the words that the message must contain.
    ("mistake", "message"),
    # One pair per mistake that is easy to make in the field.
    [
        # A decimal comma, as Brazilian spreadsheets write it.
        (cell("latitude", 3, "-22,3767"), r"line 5 .*latitude.*not a number"),
        # A decimal point that was lost.
        (cell("latitude", 3, -223.767), r"line 5 .*latitude.*-90 to 90"),
        # An empty cell needs its place, not only its existence.
        (cell("altitude_m", 4, np.nan), r"line 6 .*altitude_m.*empty"),
        # A division by zero in a spreadsheet arrives as infinity.
        (cell("altitude_m", 4, np.inf), r"line 6 .*altitude_m"),
        # Two digits typed together make a station higher than the air.
        (cell("altitude_m", 4, 245500), r"line 6 .*altitude_m"),
        # An instrument height in centimetres would be corrected a hundred times too much.
        (cell("instrument_height_m", 2, 25), r"line 4 .*instrument_height_m"),
        # 2194.86 typed as 2914.86: the mean of the three readings hides it.
        (cell("reading_2", 1, 2914.86), r"line 3 .*readings"),
        # A date that exists in no calendar.
        (cell("local_time", 2, "2017-09-31 13:30"), r"line 4 .*local_time"),
        # A clock that goes back needs the line where it happens.
        (cell("local_time", 5, "2017-09-12 11:13"), r"line 7 .*time order"),
    ],
)
# One test per pair of the list above.
def test_a_wrong_cell_is_refused_with_its_line(data: pd.DataFrame, mistake: Mistake, message: str) -> None:
    """The message names the line of the file and the column."""
    # ValueError is what version 2.0.0 promised, so old callers keep working.
    with pytest.raises(ValueError, match=message):
        # The mistake must stop the reduction.
        reduce_survey(mistake(data), Survey(**GOOD))


# 12/09 is September in Brazil and December in the United States.
def test_a_day_first_date_is_refused_and_not_guessed(data: pd.DataFrame) -> None:
    """A date with slashes may mean two days, and each day has its own tide."""
    # The same survey, with dates as a Brazilian spreadsheet exports them.
    slashes = data.assign(local_time=pd.to_datetime(data["local_time"]).dt.strftime("%d/%m/%Y %H:%M"))
    # Guessing would give the tide of another season without a word.
    with pytest.raises(ValueError, match=r"line 2 .*2017-09-12 09:30"):
        # The message shows the format to use.
        reduce_survey(slashes, Survey(**GOOD))


# A time that brings its own zone would be shifted twice.
def test_a_time_with_its_own_zone_is_refused(data: pd.DataFrame) -> None:
    """The offset has one home, the survey, and not the cells."""
    # The offset glued to each time.
    zoned = data.assign(local_time=data["local_time"] + "-03:00")
    # The message must say where the offset belongs.
    with pytest.raises(ValueError, match="utc_offset_hours"):
        # The zone would be applied two times.
        reduce_survey(zoned, Survey(**GOOD))


# The parameters are typed by hand, so their units are checked too.
@pytest.mark.parametrize(
    # A wrong parameter and the name that the message must contain.
    ("wrong", "message"),
    # One or two pairs per parameter.
    [
        # Rock density in kg/m3 makes a slab a thousand times too heavy.
        ({"density": 2670}, "g/cm3"),
        # A slab with negative mass does not exist.
        ({"density": -2.67}, "g/cm3"),
        # Gravity in m/s2.
        ({"base_gravity_mgal": 9.78789852}, "mGal"),
        # Not a number spreads to every result.
        ({"base_gravity_mgal": float("nan")}, "mGal"),
        # Minutes in place of hours.
        ({"utc_offset_hours": -180}, "utc_offset_hours"),
        # A name that is not on the list.
        ({"ellipsoid": "SAD69"}, "ellipsoid"),
    ],
)
# One test per pair of the list above.
def test_a_wrong_parameter_is_refused(data: pd.DataFrame, wrong: dict[str, Any], message: str) -> None:
    """A parameter in another unit stops the reduction."""
    # Same exception as for the table.
    with pytest.raises(ValueError, match=message):
        # The check may happen in Survey or in reduce_survey; both are before any result.
        reduce_survey(data, Survey(**{**GOOD, **wrong}))


# A serial number looks like a number, so people type it like one.
def test_the_meter_can_be_typed_as_a_number(data: pd.DataFrame) -> None:
    """Meter 965 and meter "965" are the same instrument."""
    # Same survey, meter without quotes.
    result = reduce_survey(data, Survey(**{**GOOD, "meter": 965}))
    # The first calibrated reading of the example.
    assert result["reading_mgal"].iloc[0] == pytest.approx(2405.1167, abs=1e-4)


# A wrong sign moves the clock by twice the offset, and the loop still closes.
def test_an_offset_far_from_the_longitude_is_warned(data: pd.DataFrame) -> None:
    """+3 hours in Brazil is almost always a lost minus sign."""
    # A warning and not an error, because political time zones can be strange.
    with pytest.warns(UserWarning, match="longitude"):
        # The reduction still runs.
        reduce_survey(data, Survey(**{**GOOD, "utc_offset_hours": 3.0}))


# The base is one mark on the ground, so it has one place.
def test_a_base_with_two_places_is_warned(data: pd.DataFrame) -> None:
    """The last row should repeat the coordinates of the first one."""
    # The height of the base typed differently on the way back.
    moved = cell("altitude_m", 8, 52)(data)
    # Repeated satellite positions differ a little, so this is a warning.
    with pytest.warns(UserWarning, match=r"line 10 .*altitude_m"):
        # The reduction still runs.
        reduce_survey(moved, Survey(**GOOD))
