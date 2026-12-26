"""Reduction of relative gravity surveys, from meter readings to Bouguer anomalies.

What it does: gives the public names of the package one short address.
Who calls it: any program that writes `from grared import ...`, and the command line.
What it returns: the functions and records listed in __all__; nothing runs on import.

    your table + Survey(...) -> reduce_survey() -> table with every correction as a column
                                     +-> uncertainty_budget() -> how far each number may be off
"""

# The two kinds of answer that are not a number: a refusal and a doubt.
from .errors import SurveyError, SurveyWarning

# The main function.
from .reduction import reduce_survey

# The parameters of one survey.
from .survey import Survey

# The error budget and its inputs.
from .uncertainty import Sigma, reading_sigma, uncertainty_budget

# Names outside this list may change without notice.
__all__ = [
    # Assumed standard uncertainties of the inputs.
    "Sigma",
    # Meter, base gravity, clock, density and ellipsoid.
    "Survey",
    # Raised when the input cannot give a right answer.
    "SurveyError",
    # Given when the input is unusual but may be right.
    "SurveyWarning",
    # Scatter of the readings, measured on repeated stations.
    "reading_sigma",
    # From readings to anomalies.
    "reduce_survey",
    # From input uncertainties to the uncertainty of each anomaly.
    "uncertainty_budget",
]
