"""Prove that the simulator on the page computes what the Python package computes.

What it does: solves 300 random cases in both languages and compares every correction.
Who calls it: pytest, on every push; it is skipped, with a message, where Node is not installed.
What it returns: nothing; a difference above one millionth of a mGal stops the CI.

    random controls --+--> simulator.js in Node: solve() --+
                      +--> synthetic_readings()            +--> same numbers?
                           + reduce_survey() in Python  ---+
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Cases travel to Node and back as JSON.
import json

# Looks for the optional program.
import shutil

# Runs Node as a separate program.
import subprocess

# Paths work the same on all systems.
from pathlib import Path

# Random positions of the controls.
import numpy as np

# The invented survey is a table.
import pandas as pd

# Skips and comparisons.
import pytest

# The package that the page claims to follow.
from grared import Survey, reduce_survey

# The steps alone, for the case without tide, which the package does not offer.
from grared.corrections import drift, free_air, normal_gravity, slab, tripod

# The perfect meter over a hidden anomaly.
from grared.synthetic import PERFECT_METER, synthetic_readings

# The file that the page contains.
SCRIPT = Path(__file__).resolve().parents[1] / "docs" / "site" / "simulator.js"
# Gravity at the base of the simulator.
BASE_GRAVITY = 978789.852
# The path of the script arrives as the first argument and the cases on standard input.
PROGRAM = """
const { solve } = require(process.argv[1]);
const cases = JSON.parse(require("fs").readFileSync(0));
console.log(JSON.stringify(cases.map(solve)));
"""


# The same experiment as solve(), written with the functions of the package.
def in_python(case: dict[str, float | str]) -> dict[str, float]:
    """Return the corrections and the anomaly of one case."""
    # Hours after midnight become times of the day of the example.
    day = pd.Timestamp("2017-09-12")
    # What nature sees: base, station, base.
    places = pd.DataFrame(
        # Column by column, base first and last.
        {
            # The loop closes at the same name.
            "station": ["base", "hill", "base"],
            # 06:00, the chosen hour and 20:00.
            "local_time": [day + pd.Timedelta(hours=float(hour)) for hour in (6, case["hour"], 20)],
            # The tripods of the simulator.
            "instrument_height_m": [0.25, 0.4, 0.25],
            # Only the station moves.
            "latitude": [-22.8956, float(case["lat"]), -22.8956],
            # The station lies to the west of the base.
            "longitude": [-43.2233, -44.7, -43.2233],
            # The true heights.
            "altitude_m": [25.0, float(case["alt"]), 25.0],
        }
    )
    # The true clock and the true rock.
    truth = Survey(PERFECT_METER, BASE_GRAVITY, -3, 2.67)
    # The dial of a perfect meter over -100 mGal.
    data = synthetic_readings(places, truth, -100, float(case["drift"]))
    # What the reader wrote down: another height, another clock, another density.
    data["altitude_m"] += [0.0, float(case["error"]), 0.0]
    # A lost minus sign changes only the offset.
    used = Survey(PERFECT_METER, BASE_GRAVITY, 3 if case["clock"] == "sign" else -3, float(case["density"]))
    # The package, with all its steps.
    result = reduce_survey(data, used)
    # One row, the station.
    row = result.iloc[1]
    # The answer with tide.
    found = {"tide": row["tide"], "drift": row["drift"], "anomaly": row["bouguer_anomaly"]}
    # The page also offers to forget the tide.
    if case["clock"] == "none":
        # The dial and the tripod alone.
        bare = data["reading_1"].to_numpy() + tripod(data["instrument_height_m"].to_numpy())
        # The line between the two base readings, with the tide still inside.
        line = drift(bare, np.array([0.0, float(case["hour"]) - 6, 14.0]))
        # Height as it was written down.
        height = data["altitude_m"].to_numpy()
        # The same last steps as in reduction.py.
        gravity = BASE_GRAVITY + bare - line - bare[0] + free_air(height) - slab(height, used.density)
        # Only the station matters.
        anomaly = gravity[1] - normal_gravity(data["latitude"].to_numpy(), "WGS84")[1]
        # No tide was used.
        found = {"tide": 0.0, "drift": line[1], "anomaly": anomaly}
    # Terms that do not depend on the clock.
    base = result.iloc[0]
    # The difference to the base is what the page shows for latitude.
    found |= {"latitude": row["normal_gravity"] - base["normal_gravity"], "tripod": row["tripod_correction"]}
    # Height and rock.
    found |= {"freeAir": row["free_air_correction"], "slab": row["bouguer_correction"]}
    # Plain numbers for the comparison.
    return {name: float(value) for name, value in found.items()}


# Warnings about the wrong clock and the perfect meter are part of the experiment.
@pytest.mark.filterwarnings("ignore::grared.SurveyWarning")
@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed; the page is checked in the CI")
def test_the_simulator_agrees_with_the_package() -> None:
    """Six corrections and the anomaly are the same in both languages."""
    # One seed, so a failure can be repeated.
    rng = np.random.default_rng(2017)
    # Random positions of all controls, inside their limits.
    cases: list[dict[str, float | str]] = [
        # One record per case, with the names of the page.
        {
            # From the far south to the far north.
            "lat": round(rng.uniform(-60, 60), 1),
            # From the sea to the high Andes.
            "alt": round(rng.uniform(0, 5000)),
            # Quarter hours, as on the slider.
            "hour": float(rng.integers(26, 79)) / 4,
            # Both directions of drift.
            "drift": round(rng.uniform(-0.05, 0.05), 3),
            # The three clocks in turn.
            "clock": ("right", "sign", "none")[index % 3],
            # Metres of error in height.
            "error": round(rng.uniform(-10, 10), 1),
            # From sediment to heavy rock.
            "density": round(rng.uniform(1.8, 3.2), 2),
        }
        # Enough to meet every combination of signs.
        for index in range(300)
    ]
    # Both paths of the program are given, so the working folder does not matter.
    command = ["node", "-e", PROGRAM, str(SCRIPT)]
    # All cases in one call, because starting Node is the slow part.
    done = subprocess.run(command, input=json.dumps(cases), capture_output=True, text=True, check=True)
    # Compare case by case.
    for case, answer in zip(cases, json.loads(done.stdout), strict=True):
        # The same case in Python.
        for name, expected in in_python(case).items():
            # Six-digit gravity leaves about nine good decimals.
            assert answer[name] == pytest.approx(expected, abs=1e-6), (name, case)
        # The trap: the base always closes, whatever is wrong.
        assert abs(answer["closing"]) < 1e-9
