"""Read a survey with suspicion: every cell is checked before any physics runs.

What it does: checks the parameters and the table, and collects all faults before it stops.
Who calls it: reduction.py, at the start of every reduction.
What it returns: a clean table of numbers and times, or a SurveyError that names each line.

    raw table -> columns there? -> numbers and times? -> inside limits? -> closed loop? -> clean table
                     |                  |                     |                |
                     +------------------+---------------------+----------------+-> SurveyError
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# math knows whether a number is finite.
import math

# re recognises the one date format that cannot be misread.
import re

# warnings carries the doubts that do not stop the work.
import warnings

# The parameters are a fixed record.
from dataclasses import dataclass

# Spreadsheet readers give datetime objects in place of text.
from datetime import datetime

# Limits are compared on whole columns at once.
# A survey is a table.
import pandas as pd

# Known ellipsoids live beside their formulas.
from .corrections import ELLIPSOIDS

# How to refuse, how to doubt, and how to name a line.
from .errors import SurveyError, SurveyWarning, line

# The operator reads the dial three times at each station.
READINGS = ["reading_1", "reading_2", "reading_3"]
# Lowest and highest value that a place on Earth or a tripod can have.
LIMITS = {
    # Degrees; south is negative.
    "latitude": (-90.0, 90.0),
    # Degrees east; maps that count from 0 to 360 are accepted, because the tide is the same.
    "longitude": (-180.0, 360.0),
    # From under the shore of the Dead Sea to just above Everest.
    "altitude_m": (-500.0, 9000.0),
    # Height of the meter over the mark; slightly negative when the mark stands on a pillar.
    "instrument_height_m": (-1.0, 3.0),
}
# Every column that the reduction needs.
REQUIRED = ["station", "local_time", *READINGS, *LIMITS]
# Three readings of one station that differ by more counter units than this hold a typing error.
MAX_SPREAD = 1.0
# Year first cannot be confused, while 12/09 is a different day in Brazil and in the United States.
ISO_TIME = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?")
# The same format with its own zone at the end.
ZONED_TIME = re.compile(ISO_TIME.pattern + r"\s*(Z|[+-]\d{2}:?\d{2})")
# Legal time follows the Sun within about three and a half hours everywhere people live.
MAX_CLOCK_GAP = 3.5
# About ten metres on the ground, in degrees; repeated satellite positions usually stay inside it.
SAME_PLACE_DEGREES = 1e-4
# One metre of height, which already moves the anomaly by 0.2 mGal.
SAME_HEIGHT_M = 1.0
# A long list of faults has one cause, so the message stops here.
MAX_FAULTS = 10


# Frozen, so that a survey cannot change between the check and the use.
@dataclass(frozen=True)
class Survey:
    """One loop: it starts and ends at the same base station."""

    # Serial number that selects the calibration table.
    meter: str
    # Absolute gravity at the mark of the base; it lifts all relative values.
    base_gravity_mgal: float
    # Local time minus UTC, because the Moon does not know political time.
    utc_offset_hours: float
    # Density of the slab in g/cm3; 2.67 is the usual value for crystalline crust.
    density: float = 2.67
    # Formula for normal gravity.
    ellipsoid: str = "WGS84"

    # Python calls this right after the record is filled.
    def __post_init__(self) -> None:
        """Refuse a parameter that is in another unit."""
        # Serial numbers look like numbers, and the table stores them as text.
        object.__setattr__(self, "meter", str(self.meter))
        # Gravity on the ground goes from about 976,000 to 984,000 mGal.
        if not 970_000 <= self.base_gravity_mgal <= 990_000:
            # Not a number also lands here, because every comparison with it is false.
            raise SurveyError(f"base gravity {self.base_gravity_mgal} is not absolute gravity in mGal, e.g. 978789.852")
        # Civil offsets go from UTC-12 to UTC+14.
        if not -12 <= self.utc_offset_hours <= 14:
            # A value such as -180 is in minutes.
            raise SurveyError(f"utc_offset_hours {self.utc_offset_hours} must be hours between -12 and 14")
        # Five is denser than any rock slab; zero removes the slab on purpose.
        if not 0 <= self.density <= 5:
            # 2670 is the usual slip.
            raise SurveyError(f"density {self.density} must be in g/cm3, between 0 and 5, e.g. 2.67")
        # The name must match a formula.
        if self.ellipsoid not in ELLIPSOIDS:
            # List the choices, so nobody has to open the code.
            raise SurveyError(f"unknown ellipsoid '{self.ellipsoid}': use {', '.join(ELLIPSOIDS)}")


# One cell of text becomes one moment, or a reason.
def _moment(cell: object) -> pd.Timestamp | str:
    """Return the time in a cell, or the words that say why there is none."""
    # Empty cells read from a CSV are "not a number".
    if cell is None or cell is pd.NaT or (isinstance(cell, float) and math.isnan(cell)):
        # The same word as for the number columns.
        return "is empty"
    # Text is what a CSV gives; anything else must already be a time.
    text = cell.isoformat() if isinstance(cell, datetime) else str(cell).strip()
    # A zone inside the cell would be applied together with the survey offset.
    if ZONED_TIME.fullmatch(text):
        # Say where the offset belongs.
        return f"'{text}' has its own zone: write local time and give the zone once, in utc_offset_hours"
    # Any other shape could be read as two different days.
    if not ISO_TIME.fullmatch(text):
        # Show a good example.
        return f"'{text}' must be written year first, like 2017-09-12 09:30"
    # The shape can be right and the date still impossible.
    try:
        # pandas keeps the microseconds that the tide does not need but a file may have.
        return pd.Timestamp(text)
    # The 31st of September ends here.
    except ValueError:
        # Give the text back, because the slip is in it.
        return f"'{text}' is not a real date and time"


# Each check returns its faults as (position, words), so they can be sorted by line.
def _numbers(raw: pd.DataFrame, clean: pd.DataFrame) -> list[tuple[int, str]]:
    """Return a fault for each cell that is empty, not a number or outside its limits."""
    # Faults of all number columns.
    faults: list[tuple[int, str]] = []
    # Dial readings only need to be finite here; the calibration table has its own limits.
    for column in [*READINGS, *LIMITS]:
        # Readings have no limit in this file.
        low, high = LIMITS.get(column, (-math.inf, math.inf))
        # Walk along both versions of the cell.
        for position, (before, after) in enumerate(zip(raw[column], clean[column], strict=True)):
            # An empty cell reads as "not a number", an empty text does not.
            if pd.isna(before) or str(before).strip() == "":
                # Position first, for sorting.
                faults.append((position, f"{column} is empty"))
            # Text that is not a number turned into "not a number" in the clean version.
            elif math.isnan(after):
                # The decimal comma is the usual reason in Brazil.
                faults.append((position, f"{column} '{before}' is not a number (use a decimal point)"))
            # Infinity passes no limit, and readings have only this test.
            elif math.isinf(after) or not low <= after <= high:
                # Say the limits, because they also tell the unit.
                faults.append((position, f"{column} {after:g} is outside {low:g} to {high:g}"))
    # An empty list means that all numbers can be used.
    return faults


# A typing error in one of three readings disappears in the mean, so it is caught before.
def _spread(clean: pd.DataFrame) -> list[tuple[int, str]]:
    """Return a fault for each station whose three readings disagree."""
    # Largest minus smallest, per station.
    spread = clean[READINGS].max(axis=1) - clean[READINGS].min(axis=1)
    # Only the stations over the limit.
    return [
        # The size of the difference helps to find the wrong digit.
        (position, f"the three readings differ by {gap:g} counter units: check for a typing error")
        # Same order as the table.
        for position, gap in enumerate(spread)
        # Real scatter is a few hundredths.
        if gap > MAX_SPREAD
    ]


# A clock that goes back would give a negative step on the drift line.
def _order(times: list[pd.Timestamp]) -> list[tuple[int, str]]:
    """Return a fault for each reading that is earlier than the one before."""
    # Compare each time with its neighbour.
    return [
        # Show both times, because either can be the wrong one.
        (position, f"{now} is before {previous}: readings must be in time order")
        # The first reading has nothing before it.
        for position, (previous, now) in enumerate(zip(times, times[1:], strict=False), start=1)
        # Two stations in the same minute are possible.
        if now < previous
    ]


# Doubts are given after all checks, when the table is known to be readable.
def _doubts(clean: pd.DataFrame, survey: Survey) -> None:
    """Warn about inputs that are possible but look like a slip."""
    # The Sun moves fifteen degrees per hour, so longitude gives the natural clock of the place.
    solar = float(clean["longitude"].iloc[0]) / 15
    # Distance around a clock of 24 hours, so that both sides of the date line agree.
    gap = abs((survey.utc_offset_hours - solar + 12) % 24 - 12)
    # Beyond this no country sets its clocks.
    if gap > MAX_CLOCK_GAP:
        # A lost minus sign is the usual cause.
        warnings.warn(
            # The loop closes even with a wrong clock, so nothing else would reveal it.
            f"UTC offset {survey.utc_offset_hours:+g} h is {gap:.1f} h away from the longitude: check its sign",
            # The class lets a caller filter only our warnings.
            SurveyWarning,
            # Point at the line of the user and not at this one.
            stacklevel=4,
        )
    # First and last row are the same mark.
    first, last = clean.iloc[0], clean.iloc[-1]
    # Each coordinate has its own tolerance.
    limits = {"latitude": SAME_PLACE_DEGREES, "longitude": SAME_PLACE_DEGREES, "altitude_m": SAME_HEIGHT_M}
    # One warning per coordinate that moved.
    for column, limit in limits.items():
        # A larger difference means that one of the two rows is wrong.
        if abs(last[column] - first[column]) > limit:
            # Name the closing line and show both values.
            place = line(len(clean) - 1, last["station"])
            # Only the anomaly of the base row depends on it, so the work goes on.
            warnings.warn(
                # Both values, because either can be the wrong one.
                f"{place}: {column} {last[column]:g} differs from {first[column]:g} on line 2, the same base",
                # The class lets a caller filter only our warnings.
                SurveyWarning,
                # Point at the line of the user and not at this one.
                stacklevel=4,
            )


# Every fault is reported in one go, so that a file is corrected once and not ten times.
def _refuse(faults: list[tuple[int, str]], stations: list[object]) -> None:
    """Raise one error with all faults, or do nothing."""
    # No fault, no error.
    if not faults:
        # The normal case.
        return
    # Sorted by line, as the person will walk through the file.
    found = [f"{line(position, stations[position])}: {words}" for position, words in sorted(faults)]
    # A column in the wrong unit fails on every line, and ten examples are enough.
    more = [f"... and {len(found) - MAX_FAULTS} more"] if len(found) > MAX_FAULTS else []
    # One fault per line reads well on a screen.
    raise SurveyError("\n".join([*found[:MAX_FAULTS], *more]))


# The only function that the rest of the package uses.
def checked(data: pd.DataFrame, survey: Survey) -> pd.DataFrame:
    """Return a table of numbers and times that is safe to reduce, or raise SurveyError."""
    # A wrong column name makes every later message confusing, so it comes first.
    missing = [column for column in REQUIRED if column not in data]
    # Stop with the names.
    if missing:
        # The list can be compared with the first line of the file.
        raise SurveyError(f"missing columns: {missing}")
    # Two readings of the base and one station are the smallest loop.
    if len(data) < 3:
        # Say how many rows there are.
        raise SurveyError(f"a loop needs a base station, one station and the return to base: {len(data)} rows found")
    # Station names are kept as they are, for messages and for the result.
    stations: list[object] = data["station"].tolist()
    # A new table with the same index, so that the result lines up with the input.
    clean = data[["station"]].copy()
    # Each number column is read again, because one bad cell turns a whole column into text.
    for column in [*READINGS, *LIMITS]:
        # coerce marks what is not a number instead of stopping at the first one.
        clean[column] = pd.to_numeric(data[column], errors="coerce").astype(float)
    # Times are read cell by cell, so that each one can have its own message.
    moments = [_moment(cell) for cell in data["local_time"]]
    # A text in place of a time is a fault.
    faults = [(position, f"local_time {found}") for position, found in enumerate(moments) if isinstance(found, str)]
    # Numbers, limits and readings are reported together with the times.
    _refuse([*faults, *_numbers(data, clean), *_spread(clean)], stations)
    # From here on every moment is a time.
    times = [found for found in moments if isinstance(found, pd.Timestamp)]
    # Order makes sense only when all times are readable.
    _refuse(_order(times), stations)
    # The drift line needs the same mark at both ends.
    if stations[0] != stations[-1]:
        # Name both ends, because either can be the typing error.
        ends = f"it starts at {stations[0]} and ends at {stations[-1]}"
        # The drift needs the same mark twice.
        raise SurveyError(f"the loop must return to its base station: {ends}")
    # Without elapsed time the drift would be divided by zero.
    if times[0] == times[-1]:
        # All readings carry the same minute.
        raise SurveyError("first and last reading have the same time: drift cannot be solved")
    # The times join the table with the same index.
    clean["local_time"] = pd.Series(times, index=clean.index)
    # The table is readable; now say what looks odd.
    _doubts(clean, survey)
    # Safe for the physics.
    return clean
