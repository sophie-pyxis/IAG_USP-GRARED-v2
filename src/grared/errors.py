"""The two ways in which the package says that something is wrong with a survey.

What it does: names a refusal and a doubt, so that a program can tell them apart.
Who calls it: survey.py, calibration.py and reduction.py raise them; cli.py prints them.
What it returns: two classes and one small helper that writes the line of a file.

    input cannot be right      -> SurveyError   -> no result at all
    input is probably a slip   -> SurveyWarning -> result, with a sentence beside it
"""


# ValueError is the parent, because version 2.0.0 raised it and callers may already catch it.
class SurveyError(ValueError):
    """The survey cannot be reduced; the message says which line and why."""


# UserWarning is the parent, so the usual Python filters can silence it or make it an error.
class SurveyWarning(UserWarning):
    """The survey was reduced, but one input looks like a slip."""


# People look for a fault in the file, so positions are translated into file lines.
def line(position: int, station: object) -> str:
    """Return the place of a reading as a person sees it in the CSV file."""
    # Positions start at zero and line 1 holds the column names, so the first reading is on line 2.
    return f"line {position + 2} (station {station})"
