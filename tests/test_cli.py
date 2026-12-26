"""Prove that the command line works from an install and speaks plainly when something is wrong.

What it does: runs `python -m grared` as a separate program, as a person would.
Who calls it: pytest, on every push.
What it returns: nothing; a stack trace or a wrong table stops the CI.

    python -m grared survey.csv ... -> exit 0 and a table
                                    -> exit 2 and one clear sentence, never a stack trace
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Runs the program in its own process.
import subprocess

# The Python that runs the tests also runs the program.
import sys

# Paths work the same on all systems.
from pathlib import Path

# Reads the result back.
import pandas as pd

# Compares numbers with a tolerance.
import pytest

# The nine readings of the README.
EXAMPLE = Path(__file__).parents[1] / "examples" / "survey.csv"
# The parameters of the README.
OPTIONS = ["--meter", "965", "--base-gravity", "978789.852", "--utc-offset", "-3"]


# One place to start the program.
def run(*words: str) -> subprocess.CompletedProcess[str]:
    """Run the command line and return its output and exit code."""
    # -X utf8 gives the same letters on every system, also on Windows.
    command = [sys.executable, "-X", "utf8", "-m", "grared", *words]
    # Text and not bytes, because the test reads words.
    return subprocess.run(command, capture_output=True, encoding="utf-8", check=False)


# The normal use, with the result in a file.
def test_the_table_goes_to_a_file(tmp_path: Path) -> None:
    """The file holds the numbers of the README."""
    # Written where the test may write.
    target = tmp_path / "result.csv"
    # The command of the README.
    done = run(str(EXAMPLE), *OPTIONS, "--output", str(target))
    # Zero means success for the shell.
    assert done.returncode == 0, done.stderr
    # Row four is the summit, where the corrections are largest.
    assert pd.read_csv(target)["bouguer_anomaly"][4] == pytest.approx(-135.4224, abs=1e-4)


# Without a file the table is printed.
def test_the_table_is_printed() -> None:
    """The screen shows one line per reading."""
    # The same command without a file.
    done = run(str(EXAMPLE), *OPTIONS)
    # One line of names and nine readings.
    assert len(done.stdout.splitlines()) == 10, done.stderr


# The explanation is for people, so it speaks two languages.
@pytest.mark.parametrize(
    # Code of the language and a sentence that only this language has.
    ("language", "words"),
    # The same three facts: a correction, the source of the scatter, the slope of height.
    [
        # British English is the default of the repository.
        ("en-GB", ["Earth tide", "measured at 3 places visited twice", "One metre of error in height"]),
        # Brazilian Portuguese is the second language.
        ("pt-BR", ["Maré terrestre", "medida em 3 locais visitados duas vezes", "Um metro de erro na altitude"]),
    ],
)
# One test per language.
def test_the_explanation_speaks_both_languages(language: str, words: list[str]) -> None:
    """--explain shows sizes, uncertainty and the rule of the field."""
    # The command of the README with one more option.
    done = run(str(EXAMPLE), *OPTIONS, "--explain", "--language", language)
    # The summit has the same number in both languages.
    assert "-135.422" in done.stdout, done.stderr
    # Every sentence is there.
    assert all(sentence in done.stdout for sentence in words)


# A person in the field needs a sentence and not forty lines of Python.
@pytest.mark.parametrize(
    # Words typed after the program name, and what the answer must say.
    ("words", "message"),
    # One pair per common mistake.
    [
        # A file name with a typing error.
        (["nowhere.csv", *OPTIONS], "nowhere.csv"),
        # A meter that is not in the tables.
        ([str(EXAMPLE), "--meter", "1", *OPTIONS[2:]], "no calibration table"),
        # A density in kg/m3.
        ([str(EXAMPLE), *OPTIONS, "--density", "2670"], "g/cm3"),
    ],
)
# One test per pair of the list above.
def test_a_mistake_gives_a_sentence_and_not_a_stack_trace(words: list[str], message: str) -> None:
    """Exit code 2 and the reason."""
    # Run the wrong command.
    done = run(*words)
    # Two is the usual code for a wrong command.
    assert done.returncode == 2
    # The reason is there.
    assert message in done.stderr
    # Python internals are not.
    assert "Traceback" not in done.stderr
