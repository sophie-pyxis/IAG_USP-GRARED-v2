"""Prove that a dial reading becomes mGal only where the calibration table has a measured factor.

What it does: checks the table itself, the end of the table and the rows that are in doubt.
Who calls it: pytest, on every push.
What it returns: nothing; a number invented outside the table stops the CI.

    counter -> row of the table -> mGal = value + (counter - row) x factor
       +-> above the last row: refused       +-> row in doubt: number kept, warning given
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Paths work the same on all systems.
from pathlib import Path

# A small table for the example of the maker.
import numpy as np

# The table is a CSV.
import pandas as pd

# Checks for errors and warnings.
import pytest

# Only public names, so these tests also ran on version 2.0.0, where three of the rules failed.
from grared import Survey, calibration, reduce_survey

# The repository is the folder above tests/.
ROOT = Path(__file__).parents[1]
# One row per meter and per hundred counter units.
TABLE = pd.read_csv(ROOT / "src" / "grared" / "data" / "calibration.csv", dtype={"meter": str})


# Every test needs the same loop with another dial reading.
def loop(middle: float) -> pd.DataFrame:
    """Return the first, second and last row of the example, with a chosen middle reading."""
    # Three rows are the smallest loop.
    data = pd.read_csv(ROOT / "examples" / "survey.csv").iloc[[0, 1, 8]]
    # The three readings of the middle row get the same value.
    data.loc[data["station"] == 2, ["reading_1", "reading_2", "reading_3"]] = middle
    # Ready for the package.
    return data


# In each table the next value is this value plus one hundred factors, up to rounding.
def test_only_one_row_of_the_table_breaks_its_own_rule() -> None:
    """978 of 980 steps agree within 0.02 mGal; the two others meet at one row."""
    # Steps that do not agree, as meter and counter.
    broken: list[tuple[str, int]] = []
    # Each meter has its own table.
    for meter, rows in TABLE.groupby("meter"):
        # Value expected in the next row.
        expected = rows["mgal"] + 100 * rows["factor"]
        # Distance to the value that is really there; the last row has no next one.
        gap = (expected - rows["mgal"].shift(-1)).abs().iloc[:-1]
        # Rounding of factor and value explains up to 0.02 mGal.
        broken += [(str(meter), int(rows.loc[index, "counter"])) for index in gap.index[gap > 0.02]]
    # Both steps touch the row 2400, so that one value is the suspect.
    assert broken == [("965", 2300), ("965", 2400)]


# The last row marks the end of the scale; its factor of 1.0 was never measured.
@pytest.mark.parametrize("meter", sorted(TABLE["meter"].unique()))
def test_a_reading_above_the_table_is_refused(meter: str) -> None:
    """Version 2.0.0 accepted 7000 to 7099 and used a factor that is only a placeholder."""
    # The end of the table is the end of what is known about the instrument.
    with pytest.raises(ValueError, match="calibration range"):
        # Half way into the interval that has no factor.
        reduce_survey(loop(7050), Survey(meter, 978789.852, -3))


# The last row itself is a tabulated value and stays valid.
def test_the_last_tabulated_reading_is_accepted() -> None:
    """Counter 7000 needs no factor, so it is still inside the table."""
    # Meter 965 ends at 7076.59 mGal.
    result = reduce_survey(loop(7000), Survey("965", 978789.852, -3))
    # The value comes straight from the table.
    assert result["reading_mgal"].iloc[1] == pytest.approx(7076.59)


# The doubt cannot be settled without the sheet of the maker, so the reader must hear about it.
def test_the_doubtful_row_keeps_its_number_and_gives_a_warning() -> None:
    """Readings of meter 965 from 2400 to 2499 may be 0.10 mGal too low."""
    # A warning goes with the result.
    with pytest.warns(UserWarning, match=r"line 3 .*2400"):
        # Inside the row in doubt.
        result = reduce_survey(loop(2450), Survey("965", 978789.852, -3))
    # The number is the one of version 2.0.0: 2423.47 + 50 x 1.01109.
    assert result["reading_mgal"].iloc[1] == pytest.approx(2474.0245)


# The manual of the maker shows one conversion with all its numbers.
def test_the_rule_gives_the_worked_example_of_the_maker(monkeypatch: pytest.MonkeyPatch) -> None:
    """LaCoste and Romberg, manual of models G and D, page 1-8: 2654.32 is 2674.96 mGal."""
    # The part of the table printed in the manual: counter, value and factor.
    rows = np.array([[2500, 2600, 2700], [2519.42, 2620.21, 2721.01], [1.00794, 1.00799, 1.00805]])
    # The package sees that table under the name "manual".
    monkeypatch.setattr(calibration, "_tables", lambda: {"manual": tuple(rows)})
    # The reading of the example.
    result = calibration.to_mgal(np.array([2654.32]), "manual", [1])
    # The manual rounds to two decimals, and rounds the product first.
    assert result[0] == pytest.approx(2674.96, abs=0.006)
    # The same page shows how a table is built: next value = value + 100 factors.
    assert rows[1][1:] == pytest.approx(rows[1][:-1] + 100 * rows[2][:-1], abs=0.01)


# A table of ones converts nothing.
def test_a_meter_without_a_real_table_gives_a_warning() -> None:
    """The table of meter 915 has a factor of exactly 1 everywhere."""
    # The user must know that counter units are probably not mGal.
    with pytest.warns(UserWarning, match="915"):
        # The numbers stay as they were.
        reduce_survey(loop(2195), Survey("915", 978789.852, -3))
