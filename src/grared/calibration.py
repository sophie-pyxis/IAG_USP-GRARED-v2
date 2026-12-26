"""Turn the counter of a gravity meter into mGal with the table of that instrument.

What it does: finds the table row of each reading and adds the rest with the factor of the row.
Who calls it: reduction.py, as the first step after the input checks.
What it returns: an array in mGal; a SurveyError outside the table, a SurveyWarning on a doubtful row.

    counter 2381.74 -> row 2300 -> 2322.48 + (2381.74 - 2300) x 1.01097 = 2405.1167 mGal
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# warnings carries the doubts about the table itself.
import warnings

# The table is read once per process.
from functools import cache

# Finds data files inside an installed package, even inside a zip.
from importlib.resources import files

# Whole columns at once.
import numpy as np

# The table is a CSV.
import pandas as pd

# The type of a column of numbers.
from .corrections import Column

# How to refuse, how to doubt, and how to name a line.
from .errors import SurveyError, SurveyWarning, line

# Rows whose value breaks the rule "next value = this value + 100 factors"; see decision 0005.
DOUBTFUL = {("965", 2400): "its value looks 0.10 mGal too low"}


# Reading the file for each survey would be slow when a program reduces many loops.
@cache
def _tables() -> dict[str, tuple[Column, Column, Column]]:
    """Return counter, mGal and factor of every meter."""
    # The path works from a source folder and from an installed wheel.
    with files("grared").joinpath("data/calibration.csv").open(encoding="utf-8") as handle:
        # Serial numbers are names, so they stay text.
        table = pd.read_csv(handle, dtype={"meter": str, "counter": float, "mgal": float, "factor": float})
    # One entry per instrument.
    return {
        # Three columns in the order of the file, which is the order of the counter.
        str(meter): (rows["counter"].to_numpy(), rows["mgal"].to_numpy(), rows["factor"].to_numpy())
        # groupby keeps the order inside each group.
        for meter, rows in table.groupby("meter")
    }


# The one step of the chain that depends on the instrument and not on the place.
def to_mgal(counter: Column, meter: str, stations: list[object]) -> Column:
    """Return the readings in mGal; they are relative, because the meter has no absolute zero."""
    # The tables of all instruments.
    tables = _tables()
    # Another table would give numbers that look right and are up to seven per cent off.
    if meter not in tables:
        # List the instruments, because the reader may have typed one digit wrong.
        known = ", ".join(sorted(tables, key=int))
        # The message ends with the list, so that it can be read on its own.
        raise SurveyError(f"no calibration table for meter '{meter}': tables exist for {known}")
    # The three columns of this instrument.
    steps, values, factors = tables[meter]
    # The last row closes the scale: it has a value, but its factor of 1.0 was never measured.
    outside = np.flatnonzero((counter < steps[0]) | (counter > steps[-1]))
    # One reading outside spoils the survey.
    if len(outside):
        # Name the first one; the others usually share the cause.
        first = int(outside[0])
        # Say the range, so that the reader sees how far off it is.
        raise SurveyError(
            # The place comes first, as in all messages.
            f"{line(first, stations[first])}: reading {counter[first]:g} is outside the calibration range "
            # The limits of this instrument.
            f"{steps[0]:g} to {steps[-1]:g} of meter '{meter}'"
        )
    # The row at or just below each reading.
    row = np.searchsorted(steps, counter, side="right") - 1
    # A table in doubt is better known than hidden.
    _warn(steps[row], meter, stations, bool(np.all(factors == 1)))
    # Value of the row, plus the rest of the way with the factor of the row.
    return np.asarray(values[row] + (counter - steps[row]) * factors[row])


# The numbers are kept, so the doubt must travel in another way.
def _warn(rows: Column, meter: str, stations: list[object], identity: bool) -> None:
    """Warn when a reading depends on a table entry that cannot be trusted fully."""
    # A factor of one everywhere may mean that nobody entered the real table.
    if identity:
        # The scale can be off by up to about seven per cent, as other meters show.
        words = f"the table of meter {meter} has a factor of 1 everywhere: results are in counter units"
        # stacklevel 4 points at the call to reduce_survey.
        warnings.warn(words, SurveyWarning, stacklevel=4)
    # Look at each reading.
    for position, row in enumerate(rows):
        # Most rows have nothing to say.
        reason = DOUBTFUL.get((meter, int(row)))
        # Only a known doubt gives a warning.
        if reason:
            # The place in the file comes first, as in every message.
            place = line(position, stations[position])
            # The row can be compared with the sheet of the maker.
            words = f"{place}: calibration row {int(row)} of meter {meter} is in doubt: {reason}"
            # stacklevel 4 points at the call to reduce_survey.
            warnings.warn(words, SurveyWarning, stacklevel=4)
