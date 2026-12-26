"""Command line: grared survey.csv --meter 965 --base-gravity 978789.852 --utc-offset -3

What it does: reads a CSV, reduces it, and prints or writes the table.
Who calls it: the command `grared`, `python -m grared` and the task `up`.
What it returns: exit code 0 with a table, or 2 with one clear sentence.

    CSV file + options -> reduce_survey() -> table on the screen or in a file
                              +-> --explain: size and uncertainty of every correction
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Reads the words typed after the command.
import argparse

# Results go to the screen, messages go to the error channel.
import sys

# Doubts are caught here and printed as sentences.
import warnings

# The input file is a CSV.
import pandas as pd

# The slope of the anomaly with height, for the closing remark.
from .corrections import BOUGUER, ELLIPSOIDS, FREE_AIR

# Doubts have their own class.
from .errors import SurveyWarning

# The main function.
from .reduction import reduce_survey

# The parameters of the survey.
from .survey import Survey

# The error budget and its inputs.
from .uncertainty import Sigma, reading_sigma, uncertainty_budget

# Corrections in the order in which they are applied: column, name and what it removes.
CHAIN = [
    # Millimetres to centimetres of tripod.
    ("tripod_correction", "Instrument height", "the tripod lifts the meter off the mark"),
    # Moon and Sun.
    ("tide", "Earth tide", "Moon and Sun pull the reading up and down"),
    # Subtracted, as the only effect of the instrument over time.
    ("drift", "Instrument drift", "the spring of the meter changes during the day"),
    # The largest number of all.
    ("normal_gravity", "Normal gravity", "a smooth Earth is wider and faster at the equator"),
    # The largest number that differs between neighbours.
    ("free_air_correction", "Free air", "a higher station is farther from the centre"),
    # The largest choice of the geophysicist.
    ("bouguer_correction", "Bouguer slab", "rock between sea level and the station pulls too"),
]


# The options in one place, so that --help tells the whole story.
def _options() -> argparse.ArgumentParser:
    """Return the parser of the command line."""
    # The first line of this file is the example in the help text.
    parser = argparse.ArgumentParser(prog="grared", description=(__doc__ or "").splitlines()[0])
    # The only word without a dash.
    parser.add_argument("survey", help="CSV file with one line per reading")
    # Each instrument has its own table.
    parser.add_argument("--meter", required=True, help="serial number of the gravity meter")
    # Without it all results would be relative.
    parser.add_argument("--base-gravity", type=float, required=True, help="absolute value at the base, in mGal")
    # Required, because a silent default would be a wrong tide somewhere else.
    parser.add_argument("--utc-offset", type=float, required=True, help="local time minus UTC in hours, e.g. -3")
    # The usual value for crystalline crust.
    parser.add_argument("--density", type=float, default=2.67, help="g/cm3 (default: %(default)s)")
    # Older maps need the older formulas.
    parser.add_argument("--ellipsoid", default="WGS84", choices=ELLIPSOIDS, help="formula for normal gravity")
    # A file is better than the screen for the next program.
    parser.add_argument("--output", help="CSV file; without it the table is printed")
    # For people who want to understand and not only to compute.
    parser.add_argument("--explain", action="store_true", help="show the size and the uncertainty of each correction")
    # Ready to read the words.
    return parser


# The answer to "what did each step do, and how sure are we?".
def _explanation(data: pd.DataFrame, result: pd.DataFrame, survey: Survey) -> str:
    """Return the size of each correction and the error budget as text."""
    # The highest station shows the largest corrections.
    top = int(result["altitude_m"].to_numpy().argmax())
    # One row of the result.
    row = result.iloc[top]
    # Lines of the answer.
    lines = [f"Corrections at station {row['station']}, {row['altitude_m']:g} m high, in mGal:"]
    # One line per correction, in the order of the method.
    lines += [f"  {name:<18}{row[column]:>13.3f}   {why}" for column, name, why in CHAIN]
    # The two anomalies close the list, in the order in which they are found.
    for name, column in (("Free-air anomaly", "free_air_anomaly"), ("Bouguer anomaly", "bouguer_anomaly")):
        # The same width as above keeps the decimal points in one column.
        lines.append(f"  {name:<18}{row[column]:>13.3f}")
    # The survey itself tells how good its readings are, when stations are repeated.
    scatter, pairs = reading_sigma(result)
    # Without repeats the default is used, and the text says so.
    sigma = Sigma(reading_mgal=scatter) if pairs else Sigma()
    # Say where the number comes from.
    source = f"measured on {pairs} places visited twice" if pairs else "assumed, because no place is visited twice"
    # The same row of the budget.
    budget = uncertainty_budget(data, survey, sigma).iloc[top].drop(["station", "altitude_free_air", "total_free_air"])
    # A blank line separates the two parts.
    lines += ["", f"Uncertainty of that Bouguer anomaly, one sigma (reading {sigma.reading_mgal:.3f} mGal, {source}):"]
    # The largest source first, because it is the one to improve.
    for source_name, share in budget.astype(float).sort_values(ascending=False).items():
        # Column names become words.
        lines.append(f"  {str(source_name).replace('_', ' '):<18}{share:>13.3f}")
    # The one number to remember in the field.
    slope = FREE_AIR - BOUGUER * survey.density
    # A height error is the most common large error.
    lines += ["", f"One metre of error in height moves the Bouguer anomaly by {slope:.3f} mGal."]
    # One text for the screen.
    return "\n".join(lines)


# The words come in as a list, so that a test or another program can call it.
def main(arguments: list[str] | None = None) -> int:
    """Run the command line and return the exit code."""
    # Wrong options end here with a usage line.
    options = _options().parse_args(arguments)
    # Everything that can fail because of the input is inside this block.
    try:
        # A record also checks the units of the parameters.
        survey = Survey(options.meter, options.base_gravity, options.utc_offset, options.density, options.ellipsoid)
        # Text columns stay text, so that the checks can show the wrong cell.
        data = pd.read_csv(options.survey)
        # Doubts are collected and printed as sentences, without file names of Python.
        with warnings.catch_warnings(record=True) as doubts:
            # Every doubt counts, also a repeated one.
            warnings.simplefilter("always", SurveyWarning)
            # The whole method.
            result = reduce_survey(data, survey)
        # One sentence per doubt, on the error channel, so that a redirected table stays clean.
        for doubt in doubts:
            # The same start for all, so that they are easy to search.
            print(f"grared: warning: {doubt.message}", file=sys.stderr)
        # Four decimals are a hundred times finer than the dial.
        numbers = result.select_dtypes("number").columns.drop("station", errors="ignore")
        # The explanation needs all digits, so the rounded table is a copy.
        rounded = result.assign(**{name: result[name].round(4) for name in numbers})
        # A file for the next program.
        if options.output:
            # No index column, because it has no meaning outside pandas.
            rounded.to_csv(options.output, index=False)
        # The screen for a person.
        else:
            # All columns, even on a narrow screen.
            print(rounded.to_string(index=False))
        # Only on request, because scripts read the table above.
        if options.explain:
            # The doubts were already printed once.
            with warnings.catch_warnings():
                # The budget reduces the same survey again.
                warnings.simplefilter("ignore", SurveyWarning)
                # A blank line after the table.
                print(f"\n{_explanation(data, result, survey)}")
    # ValueError covers a refused survey and a file that is not a CSV; OSError covers a missing file.
    except (ValueError, OSError) as problem:
        # The message already says which line and why.
        print(f"grared: error: {problem}", file=sys.stderr)
        # Two is the usual code for a wrong input.
        return 2
    # The table is out.
    return 0
