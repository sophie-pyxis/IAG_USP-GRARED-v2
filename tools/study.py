"""Measure everything that the README and the page say, and write it to docs/results.json.

What it does: reduces the example survey, repeats it with one mistake at a time, and compares.
Who calls it: `tasks.py demo`; tests/test_documents.py calls study() to see that the file is not stale.
What it returns: one dictionary of rounded numbers, the only source of numbers for the documents.

    examples/survey.csv -> right reduction ---+--> sizes, scatter, budget --+
                        -> one mistake each --+--> error in mGal -----------+--> docs/results.json
    tests/data/tide_reference.json -----------+--> error of the tide -------+
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The results file is JSON, readable by people and by the page builder.
import json

# Expected warnings of the wrong runs are silenced here.
import warnings

# Changes one parameter of a frozen record.
from dataclasses import replace

# Paths work the same on all systems.
from pathlib import Path

# The results mix numbers, texts and lists.
from typing import Any

# Whole columns at once.
import numpy as np

# The survey is a table.
import pandas as pd

# The public API, as any user has it.
from grared import Sigma, Survey, SurveyWarning, reading_sigma, reduce_survey, uncertainty_budget

# The constants whose doubts are measured below.
from grared.corrections import BOUGUER, FREE_AIR, Column

# The tide alone, for the curve of one day and for the comparison with astropy.
from grared.tide import tide_mgal

# The repository is the folder above tools/.
ROOT = Path(__file__).resolve().parents[1]
# The survey of the README.
SURVEY = Survey("965", 978789.852, -3)
# The three columns of the dial.
DIAL = ["reading_1", "reading_2", "reading_3"]
# Position of the summit, where the corrections are largest.
TOP = 4
# Gravity at the equator in the WGS 84 of today, from NGA; the package keeps the value of 1984.
EQUATOR_TODAY = 978032.53359
# The constant of gravitation of CODATA, in m3/(kg s2).
G_TODAY = 6.67430e-11
# The maker says that an aged meter drifts less than half a mGal per month.
MAKER_DRIFT_PER_HOUR = 0.5 / (30 * 24)


# Four decimals are finer than any claim in the documents, and equal on every computer.
def short(value: float) -> float:
    """Return a number with four decimals and without a negative zero."""
    # Adding zero turns -0.0 into 0.0.
    return round(float(value), 4) + 0.0


# An effect that is forgotten at every reading is partly hidden by the drift line.
def after_drift(effect: Column, part: Column) -> Column:
    """Return what is left of an effect after a straight line between both ends is removed."""
    # The two base readings define the line.
    return np.asarray(effect - (1 - part) * effect[0] - part * effect[-1])


# The size of each correction, for the figure of the chain.
def sizes(result: pd.DataFrame) -> dict[str, Any]:
    """Return every correction at the summit and its range over the survey."""
    # Corrections in the order of the method.
    names = ["tripod_correction", "tide", "drift", "normal_gravity", "free_air_correction", "bouguer_correction"]
    # The two answers follow the corrections.
    names += ["observed_gravity", "free_air_anomaly", "bouguer_anomaly"]
    # Value at the summit, and lowest and highest value of the day.
    return {
        # Three numbers per column.
        name: {
            # The summit carries the largest height terms.
            "summit": short(result[name].iloc[TOP]),
            # The lowest value of the nine readings.
            "low": short(result[name].min()),
            # The highest one.
            "high": short(result[name].max()),
        }
        # Same order as the list.
        for name in names
    }


# Each mistake is one that a person can make on a normal day.
def mistakes(data: pd.DataFrame, right: pd.DataFrame, part: Column) -> list[dict[str, Any]]:
    """Return the largest error in the Bouguer anomaly for one mistake at a time."""
    # The right answer.
    good = right["bouguer_anomaly"].to_numpy()

    # Runs the whole reduction again with a wrong input.
    def rerun(table: pd.DataFrame, survey: Survey = SURVEY) -> float:
        """Return the largest change of the Bouguer anomaly."""
        # Compare reading by reading and keep the worst.
        return float(np.abs(reduce_survey(table, survey)["bouguer_anomaly"].to_numpy() - good).max())

    # The summit one metre too high.
    higher = data.assign(altitude_m=data["altitude_m"] + (data.index == TOP))
    # The same digits read as the 9th of December.
    december = data.assign(local_time=data["local_time"].str.replace("2017-09-12", "2017-12-09"))
    # 2194.86 typed as 2914.86; the mean of three readings divides the slip by three.
    counter = (2914.86 - 2194.86) / 3
    # mGal between the first two stations, over counter units between them, turns the slip into mGal.
    slip = counter * right["reading_mgal"].diff().iloc[1] / data[DIAL].mean(axis=1).diff().iloc[1]
    # Name of the mistake and its largest error in mGal.
    found = [
        # The typing error of version 2.0.0, computed because the package now refuses it.
        ("One digit moved in one of three readings", float(slip)),
        # A tenth of density is the usual spread of rock.
        ("Density 2.77 in place of 2.67 g/cm3", rerun(data, replace(SURVEY, density=2.77))),
        # The classic error of a hand-held receiver.
        ("Height wrong by 1 m", rerun(higher)),
        # A lost minus sign.
        ("Clock with the wrong sign (UTC+3)", rerun(data, replace(SURVEY, utc_offset_hours=3))),
        # A meter that is trusted blindly.
        ("Drift ignored", float(np.abs(right["drift"]).max())),
        # Nobody looked at the Moon.
        ("Tide ignored", float(np.abs(after_drift(right["tide"].to_numpy(), part)).max())),
        # Day and month exchanged.
        ("12 September read as 9 December", rerun(december)),
        # A tripod that nobody measured.
        ("Tripod ignored", float(np.abs(after_drift(right["tripod_correction"].to_numpy(), part)).max())),
    ]
    # The largest error first.
    return [{"mistake": name, "error": short(size)} for name, size in sorted(found, key=lambda item: -item[1])]


# Version 2.0.0 used a factor of 1.0 above the last row; this shows what that cost.
def beyond_the_table() -> list[dict[str, Any]]:
    """Return, per meter, the reading 7050 with the placeholder and with the last measured factor."""
    # The table as it is in the package.
    table = pd.read_csv(ROOT / "src" / "grared" / "data" / "calibration.csv", dtype={"meter": str})
    # One line per meter.
    rows: list[dict[str, Any]] = []
    # Every meter ends at counter 7000.
    for meter, group in table.groupby("meter"):
        # Value of the last row, and the last factor that was measured.
        end, measured = float(group["mgal"].iloc[-1]), float(group["factor"].iloc[-2])
        # Fifty units further with a factor of one, as in version 2.0.0.
        old = end + 50
        # Fifty units further if the instrument went on as before.
        likely = end + 50 * measured
        # The difference is an error of the placeholder and not of the instrument.
        rows.append({"meter": str(meter), "old": short(old), "likely": short(likely), "error": short(likely - old)})
    # The largest error first.
    return sorted(rows, key=lambda row: -row["error"])


# The tide over one day at the base, for the figure and for the reader's intuition.
def tide_day() -> list[list[float]]:
    """Return local hour, right tide and tide with the wrong clock, every half hour."""
    # The day of the survey, in local hours.
    hours = np.arange(0, 24.5, 0.5)
    # Local midnight is three o'clock in universal time.
    utc = pd.Series(pd.Timestamp("2017-09-12 03:00") + pd.to_timedelta(hours, unit="h"))
    # The coordinates of the base.
    place = (np.full(len(hours), -22.8956), np.full(len(hours), -43.2233), np.full(len(hours), 25.0))
    # The right tide, and the one of six hours earlier, which UTC+3 would give.
    right, wrong = tide_mgal(*place, utc), tide_mgal(*place, utc - pd.Timedelta(hours=6))
    # Rows, because the figure draws points.
    return [[float(h), short(a), short(b)] for h, a, b in zip(hours, right, wrong, strict=True)]


# The tide against the values that astropy gave.
def tide_error() -> dict[str, float]:
    """Return the typical and the largest difference to the independent ephemeris."""
    # Places, dates and tides from tools/make_tide_reference.py.
    reference = json.loads((ROOT / "tests" / "data" / "tide_reference.json").read_text(encoding="utf-8"))
    # Text to timestamps.
    utc = pd.Series(pd.to_datetime(reference["utc"]))
    # Difference at every point.
    now = tide_mgal(reference["latitude"], reference["longitude"], reference["altitude_m"], utc)
    # The reference is the judge.
    gap = now - np.array(reference["tide"])
    # Number of points, typical size and worst case.
    return {"points": len(gap), "typical": short(np.sqrt(np.mean(gap**2))), "largest": short(np.abs(gap).max())}


# Everything together, without writing a file, so that a test can call it.
def study() -> dict[str, Any]:
    """Return all results as plain numbers, texts and lists."""
    # The nine readings.
    data = pd.read_csv(ROOT / "examples" / "survey.csv")
    # The right answer.
    right = reduce_survey(data, SURVEY)
    # Minutes since the first reading.
    minutes = ((right["utc"] - right["utc"][0]).dt.total_seconds() / 60).to_numpy()
    # The same as a share of the loop.
    part = minutes / minutes[-1]
    # How good the readings are, seen at the places visited twice.
    scatter, pairs = reading_sigma(right)
    # The error budget at the summit with that scatter.
    budget = uncertainty_budget(data, SURVEY, Sigma(reading_mgal=scatter)).iloc[TOP].drop("station").astype(float)
    # The closing error is the drift of the last reading.
    closing = float(right["drift"].iloc[-1])
    # Several inputs below are wrong on purpose.
    with warnings.catch_warnings():
        # Their warnings are proved in the tests and would only be noise here.
        warnings.simplefilter("ignore", SurveyWarning)
        # One mistake at a time.
        errors = mistakes(data, right, part)
        # The base with a wrong clock still agrees with itself.
        wrong = reduce_survey(data, replace(SURVEY, utc_offset_hours=3))["observed_gravity"]
    # The columns that the profile needs.
    columns = ["station", "altitude_m", "tide", "drift", "observed_gravity", "free_air_anomaly", "bouguer_anomaly"]
    # One dictionary, grouped by question.
    return {
        # How large is each correction?
        "sizes": sizes(right),
        # What does the survey look like?
        "profile": [
            # One record per reading, rounded like everything else.
            {**{name: short(row[name]) for name in columns}, "minutes": short(at)}
            # Same order as the file.
            for (_, row), at in zip(right.iterrows(), minutes, strict=True)
        ],
        # How good is the instrument on this day?
        "loop": {
            # From the first to the last reading.
            "hours": short(minutes[-1] / 60),
            # Difference between both base readings after tripod and tide.
            "closing_error": short(closing),
            # What the maker's figure for ageing would give in the same time.
            "maker_drift": short(MAKER_DRIFT_PER_HOUR * minutes[-1] / 60),
            # Scatter of one reading, from places visited twice.
            "reading_sigma": short(scatter),
            # Number of such places.
            "pairs": pairs,
        },
        # Would the loop tell us that the clock is wrong?
        "wrong_clock_closure": short(wrong.iloc[-1] - wrong.iloc[0]),
        # What does each mistake cost?
        "mistakes": errors,
        # Where does the uncertainty come from?
        "budget": {str(name): short(value) for name, value in budget.items()},
        # Are the tide formulas right?
        "tide": tide_error(),
        # What does the tide do in one day?
        "tide_day": tide_day(),
        # What did the old end of the table cost?
        "beyond_table": beyond_the_table(),
        # What do the two old constants cost?
        "constants": {
            # The same shift for every station, so no local anomaly changes.
            "wgs84_shift": short(978032.67714 - EQUATOR_TODAY),
            # The newer G makes the slab at the summit heavier.
            "slab_at_summit": short((2 * np.pi * G_TODAY * 1e8 - BOUGUER) * 2.67 * data["altitude_m"].iloc[TOP]),
            # What one metre of height is worth in the Bouguer anomaly.
            "per_metre": short(FREE_AIR - BOUGUER * 2.67),
        },
    }


# The command line version, used by the demo task.
def main() -> None:
    """Write the results file and print the part that surprises most people."""
    # Measure everything before the old file is touched.
    results = study()
    # Indented, so that a change is easy to read in Git.
    text = json.dumps(results, indent=1, sort_keys=True)
    # A final newline, as text files should end.
    (ROOT / "docs" / "results.json").write_text(text + "\n", encoding="utf-8")
    # The question of the page.
    print("Largest error in the Bouguer anomaly, in mGal, for one mistake at a time:")
    # One line per mistake, largest first.
    for row in results["mistakes"]:
        # Aligned numbers are easy to compare.
        print(f"  {row['error']:>9.3f}  {row['mistake']}")
    # The trap of the whole subject.
    print(f"With the wrong clock the loop still closes at {results['wrong_clock_closure']:.3f} mGal.")
    # Where to find the rest.
    print("All results: docs/results.json")


# Runs only as a script, never on import.
if __name__ == "__main__":
    # Writes the file and prints the summary.
    main()
