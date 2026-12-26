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

# Corrections in the order in which they are applied: column, then name and reason in both languages.
CHAIN = [
    # Millimetres to centimetres of tripod.
    (
        "tripod_correction",
        ("Instrument height", "Altura do aparelho"),
        ("the tripod lifts the meter", "o tripé levanta o aparelho"),
    ),
    # Moon and Sun.
    ("tide", ("Earth tide", "Maré terrestre"), ("Moon and Sun pull the reading", "Lua e Sol puxam a leitura")),
    # Subtracted, as the only effect of the instrument over time.
    ("drift", ("Instrument drift", "Deriva do aparelho"), ("the spring changes with time", "a mola muda com o tempo")),
    # The largest number of all.
    ("normal_gravity", ("Normal gravity", "Gravidade normal"), ("a smooth, spinning Earth", "uma Terra lisa que gira")),
    # The largest number that differs between neighbours.
    (
        "free_air_correction",
        ("Free air", "Ar livre"),
        ("the station is farther from the centre", "a estação está mais longe do centro"),
    ),
    # The largest choice of the geophysicist.
    (
        "bouguer_correction",
        ("Bouguer slab", "Placa de Bouguer"),
        ("rock above sea level pulls too", "a rocha acima do mar também puxa"),
    ),
]
# Sources of uncertainty in Portuguese; in English the names of the columns are clear enough.
SOURCES = {
    # Scatter of the dial.
    "reading": "leitura",
    # Factor of the table.
    "calibration": "calibração",
    # Tide model.
    "tide": "maré",
    # Ruler and tripod.
    "instrument_height": "altura do aparelho",
    # Known value of the base.
    "base": "base",
    # Position to the north.
    "latitude": "latitude",
    # Height, as it acts on the Bouguer anomaly.
    "altitude_bouguer": "altitude",
    # Choice of the slab.
    "density": "densidade",
    # Root of the sum of squares.
    "total_bouguer": "total",
}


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
    # The table and the messages stay in English, because other programs read them.
    parser.add_argument("--language", default="en-GB", choices=["en-GB", "pt-BR"], help="language of --explain")
    # Ready to read the words.
    return parser


# The answer to "what did each step do, and how sure are we?".
def _explanation(data: pd.DataFrame, result: pd.DataFrame, survey: Survey, portuguese: bool) -> str:
    """Return the size of each correction and the error budget as text, in one of two languages."""

    # Both languages stand side by side, so that nobody changes only one.
    def say(english: str, other: str) -> str:
        """Return the text in the chosen language."""
        # Decimal points stay in both, because the table above has them too.
        return other if portuguese else english

    # The highest station shows the largest corrections.
    top = int(result["altitude_m"].to_numpy().argmax())
    # One row of the result.
    row = result.iloc[top]
    # The station and its height open the list.
    place = f"{row['station']}, {row['altitude_m']:g} m"
    # Lines of the answer.
    lines = [
        say(f"Corrections at station {place} high, in mGal:", f"Correções na estação {place} de altitude, em mGal:")
    ]
    # One line per correction, in the order of the method.
    lines += [f"  {say(*name):<20}{row[column]:>13.3f}   {say(*why)}" for column, name, why in CHAIN]
    # The two anomalies close the list, in the order in which they are found.
    for column, name in (
        ("free_air_anomaly", ("Free-air anomaly", "Anomalia ar-livre")),
        ("bouguer_anomaly", ("Bouguer anomaly", "Anomalia Bouguer")),
    ):
        # The same width as above keeps the decimal points in one column.
        lines.append(f"  {say(*name):<20}{row[column]:>13.3f}")
    # The survey itself tells how good its readings are, when places are visited twice.
    scatter, pairs = reading_sigma(result)
    # Without repeats the default is used, and the text says so.
    sigma = Sigma(reading_mgal=scatter) if pairs else Sigma()
    # Measured or assumed is the first question of a careful reader.
    source = say(f"measured at {pairs} places visited twice", f"medida em {pairs} locais visitados duas vezes")
    # An assumption must not look like a measurement.
    source = (
        source
        if pairs
        else say("assumed, because no place is visited twice", "suposta, porque nenhum local foi repetido")
    )
    # The same row of the budget, without the columns of the other anomaly.
    budget = uncertainty_budget(data, survey, sigma).iloc[top].drop(["station", "altitude_free_air", "total_free_air"])
    # The heading says which number follows.
    heading = say("Uncertainty of that Bouguer anomaly, one sigma", "Incerteza dessa anomalia Bouguer, um sigma")
    # A blank line separates the two parts.
    lines += ["", f"{heading} ({say('one reading', 'uma leitura')}: {sigma.reading_mgal:.3f} mGal, {source}):"]
    # The largest source first, because it is the one to improve.
    for column_name, share in budget.astype(float).sort_values(ascending=False).items():
        # Column names become words.
        name_shown = say(str(column_name).replace("_", " "), SOURCES[str(column_name)])
        # The same width as in the first list.
        lines.append(f"  {name_shown:<20}{share:>13.3f}")
    # What one metre of height is worth, with the density of this survey.
    slope = f"{FREE_AIR - BOUGUER * survey.density:.3f} mGal."
    # A height error is the most common large error.
    advice = say(
        "One metre of error in height moves the Bouguer anomaly by",
        "Um metro de erro na altitude muda a anomalia Bouguer em",
    )
    # The one number to remember in the field.
    lines += ["", f"{advice} {slope}"]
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
                print(f"\n{_explanation(data, result, survey, options.language == 'pt-BR')}")
    # ValueError covers a refused survey and a file that is not a CSV; OSError covers a missing file.
    except (ValueError, OSError) as problem:
        # The message already says which line and why.
        print(f"grared: error: {problem}", file=sys.stderr)
        # Two is the usual code for a wrong input.
        return 2
    # The table is out.
    return 0
