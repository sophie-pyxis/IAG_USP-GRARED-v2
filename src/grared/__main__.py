"""Lets `python -m grared` do the same as the installed command `grared`.

What it does: starts the command line.
Who calls it: Python, when a person types `python -m grared survey.csv ...`.
What it returns: the exit code of the command line.

    python -m grared -> __main__.py -> cli.main() -> exit code
"""

# sys passes the exit code to the shell.
import sys

# The command line itself.
from .cli import main

# Zero means success, two means a wrong input.
sys.exit(main())
