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

# Corrections in the order in which they are applied: column, name and what the correction answers.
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
# The explanation in Portuguese; a missing sentence stops the test of the second language.
PORTUGUESE = {
    # Heading of the first list.
    "Corrections at the highest station": "Correções na estação mais alta",
    # Name of the first correction, also a source of uncertainty.
    "Instrument height": "Altura do aparelho",
    # Reason of the first correction.
    "the tripod lifts the meter off the mark": "o tripé levanta o aparelho acima do marco",
    # Name of the second correction.
    "Earth tide": "Maré terrestre",
    # Reason of the second correction.
    "Moon and Sun pull the reading up and down": "Lua e Sol puxam a leitura para cima e para baixo",
    # Name of the third correction.
    "Instrument drift": "Deriva do aparelho",
    # Reason of the third correction.
    "the spring of the meter changes during the day": "a mola do aparelho muda ao longo do dia",
    # Name of the fourth correction.
    "Normal gravity": "Gravidade normal",
    # Reason of the fourth correction.
    "a smooth Earth is wider and faster at the equator": "uma Terra lisa é mais larga e mais rápida no equador",
    # Name of the fifth correction.
    "Free air": "Ar livre",
    # Reason of the fifth correction.
    "a higher station is farther from the centre": "uma estação mais alta fica mais longe do centro",
    # Name of the sixth correction.
    "Bouguer slab": "Placa de Bouguer",
    # Reason of the sixth correction.
    "rock between sea level and the station pulls too": "a rocha entre o nível do mar e a estação também puxa",
    # First answer of the reduction.
    "Free-air anomaly": "Anomalia ar-livre",
    # Second answer of the reduction.
    "Bouguer anomaly": "Anomalia Bouguer",
    # Heading of the second list.
    "Uncertainty of that Bouguer anomaly, one sigma": "Incerteza dessa anomalia Bouguer, um sigma",
    # Root of the sum of squares.
    "total bouguer": "total",
    # Choice of the slab.
    "density": "densidade",
    # Scatter of the dial.
    "reading": "leitura",
    # Height, as it acts on the Bouguer anomaly.
    "altitude bouguer": "altitude",
    # Factor of the table.
    "calibration": "calibração",
    # Known value of the base.
    "base": "base",
    # Position to the north.
    "latitude": "latitude",
    # What the model does not know.
    "tide": "maré",
    # Ruler and tripod.
    "instrument height": "altura do aparelho",
    # The scatter comes from the survey itself.
    "Scatter of one reading, measured at places visited twice": "Dispersão de uma leitura, medida em locais repetidos",
    # Nobody measured the scatter.
    "Scatter of one reading, assumed": "Dispersão de uma leitura, suposta",
    # The one number to remember in the field.
    "Effect of one metre of error in height": "Efeito de um metro de erro na altitude",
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
def _explanation(data: pd.DataFrame, result: pd.DataFrame, survey: Survey, language: str) -> str:
    """Return the size of each correction and the error budget as text, in one of two languages."""

    # Numbers keep the decimal point in both languages, because the table above has it too.
    def row(name: str, value: float, why: str = "") -> str:
        """Return one line of a list, translated when needed."""
        # The dictionary is asked only for the second language.
        words = [PORTUGUESE[text] if text and language == "pt-BR" else text for text in (name, why)]
        # Fixed widths keep the decimal points in one column.
        return f"  {words[0]:<58}{value:>13.3f}   {words[1]}".rstrip()

    # A heading has no number.
    def heading(text: str, note: str) -> str:
        """Return the line above a list."""
        # The note holds facts that need no translation.
        return f"{PORTUGUESE[text] if language == 'pt-BR' else text} ({note}):"

    # The highest station shows the largest corrections.
    top = int(result["altitude_m"].to_numpy().argmax())
    # One row of the result.
    station = result.iloc[top]
    # The first list, with the place it speaks about.
    lines = [heading("Corrections at the highest station", f"{station['station']}, {station['altitude_m']:g} m, mGal")]
    # One line per correction, in the order of the method.
    lines += [row(name, station[column], why) for column, name, why in CHAIN]
    # The first anomaly closes the height and latitude part.
    lines.append(row("Free-air anomaly", station["free_air_anomaly"]))
    # The second anomaly is the answer.
    lines.append(row("Bouguer anomaly", station["bouguer_anomaly"]))
    # The survey itself tells how good its readings are, when places are visited twice.
    scatter, pairs = reading_sigma(result)
    # Without a second visit the default is used, and the text says so.
    sigma = Sigma(reading_mgal=scatter) if pairs else Sigma()
    # Columns of the other anomaly would only confuse here.
    shares = uncertainty_budget(data, survey, sigma).iloc[top].drop(["station", "altitude_free_air", "total_free_air"])
    # A blank line separates the two lists.
    lines += ["", heading("Uncertainty of that Bouguer anomaly, one sigma", "mGal")]
    # The largest source first, because it is the one to improve.
    for column_name, share in shares.astype(float).sort_values(ascending=False).items():
        # Column names become words.
        lines.append(row(str(column_name).replace("_", " "), float(share)))
    # Measured or assumed is the first question of a careful reader.
    origin = "measured at places visited twice" if pairs else "assumed"
    # The input of the largest measured share.
    lines += ["", row(f"Scatter of one reading, {origin}", sigma.reading_mgal)]
    # A height error is the most common large error.
    lines.append(row("Effect of one metre of error in height", FREE_AIR - BOUGUER * survey.density))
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
                print(f"\n{_explanation(data, result, survey, options.language)}")
    # ValueError covers a refused survey and a file that is not a CSV; OSError covers a missing file.
    except (ValueError, OSError) as problem:
        # The message already says which line and why.
        print(f"grared: error: {problem}", file=sys.stderr)
        # Two is the usual code for a wrong input.
        return 2
    # The table is out.
    return 0
