"""Prove that no number changed since version 2.0.0, on 57 surveys and 400 tide points.

What it does: repeats the frozen cases of tests/data/golden.json and compares every digit that matters.
Who calls it: pytest, on every push.
What it returns: nothing; a difference above one billionth of a mGal stops the CI.

    golden.json (inputs + numbers of 2.0.0) -> grared of today -> same numbers, or a red test
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The frozen file is JSON.
import json

# Paths work the same on all systems.
from pathlib import Path

# The type of a frozen case, which mixes text, numbers and lists.
from typing import Any

# Array comparison with a clear message on failure.
import numpy as np

# The package takes its survey as a DataFrame.
import pandas as pd

# One test per survey, so a failure names its case.
import pytest

# The public API is what users depend on.
from grared import Survey, reduce_survey

# Normal gravity by itself.
from grared.reduction import normal_gravity

# The tide by itself.
from grared.tide import tide_mgal

# The four surveys of meter 915 give the expected warning about its table of ones.
pytestmark = pytest.mark.filterwarnings("ignore:the table of meter 915")
# Read once; every test below uses a part of it.
GOLDEN = json.loads((Path(__file__).parent / "data" / "golden.json").read_text(encoding="utf-8"))
# A dial shows hundredths of a mGal; this limit is far finer and only forgives the last bits of sin and cos.
SAME = 1e-9


# The whole chain, from dial to anomaly.
@pytest.mark.parametrize("case", GOLDEN["surveys"], ids=lambda case: f"meter-{case['survey']['meter']}")
def test_reduction_gives_the_numbers_of_version_2_0_0(case: dict[str, Any]) -> None:
    """Every column of every frozen survey stays the same."""
    # Today's code on yesterday's input.
    result = reduce_survey(pd.DataFrame(case["data"]), Survey(**case["survey"]))
    # Compare column by column, so the message says which correction moved.
    for column, expected in case["result"].items():
        # rtol is zero, because gravity near 978,000 would hide a real change in a relative test.
        np.testing.assert_allclose(result[column], expected, rtol=0, atol=SAME, err_msg=column)


# The tide has the longest formulas, so it gets the widest grid.
def test_tide_gives_the_numbers_of_version_2_0_0() -> None:
    """400 places and dates from 1930 to 2079 keep their tide."""
    # Inputs and frozen outputs side by side.
    grid = GOLDEN["tide"]
    # The function wants real timestamps.
    utc = pd.Series(pd.to_datetime(grid["utc"]))
    # Today's code on the frozen points.
    now = tide_mgal(grid["latitude"], grid["longitude"], grid["altitude_m"], utc)
    # The same limit as above.
    np.testing.assert_allclose(now, grid["tide"], rtol=0, atol=SAME)


# Three formulas, each over all latitudes.
@pytest.mark.parametrize("ellipsoid", ["GRS67", "GRS80", "WGS84"])
def test_normal_gravity_gives_the_numbers_of_version_2_0_0(ellipsoid: str) -> None:
    """Every half degree from pole to pole keeps its normal gravity."""
    # Latitudes and frozen values.
    grid = GOLDEN["normal"]
    # Today's code on the frozen latitudes.
    now = normal_gravity(np.array(grid["latitude"]), ellipsoid)
    # The same limit as above.
    np.testing.assert_allclose(now, grid[ellipsoid], rtol=0, atol=SAME)
