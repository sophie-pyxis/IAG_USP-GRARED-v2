"""Freeze the numbers of version 2.0.0 so that a rewrite can be compared with them digit by digit.

What it does: runs the package on the example survey and on a wide grid of invented surveys.
Who calls it: a person, once, on the code whose numbers are to be kept; never the test suite.
What it returns: nothing; it writes tests/data/golden.json, which tests/test_golden.py reads.

    seed -> surveys + tide points + latitudes -> grared 2.0.0 -> golden.json -> test_golden.py
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# JSON keeps every digit of a float, because Python writes the shortest exact form.
import json

# Paths work the same on all systems.
from pathlib import Path

# The generator of numpy gives the same grid on every machine for one seed.
import numpy as np

# The package takes its survey as a DataFrame.
import pandas as pd

# The public API is what must not change, so the grid goes through it.
from grared import Survey, reduce_survey

# Normal gravity is also frozen alone, for each ellipsoid.
from grared.reduction import normal_gravity

# The tide is also frozen alone, over a century of dates.
from grared.tide import tide_mgal

# The repository is the folder above tests/.
ROOT = Path(__file__).resolve().parents[1]
# One fixed seed, so a second run writes the same file.
SEED = 20261225
# Every meter that has a table in the package.
METERS = ["11", "41", "257", "372", "454", "602", "613", "622", "674", "913", "914", "915", "965", "996"]
# The three normal gravity formulas on offer.
ELLIPSOIDS = ["GRS67", "GRS80", "WGS84"]
# Text columns are not compared as numbers.
NUMBERS = [
    # Output of the calibration table.
    "reading_mgal",
    # Output of the Longman formulas.
    "tide",
    # Straight line between the two base readings.
    "drift",
    # Gravity at the station, tied to the base.
    "observed_gravity",
    # Gravity of the smooth ellipsoid at that latitude.
    "normal_gravity",
    # First result that a map can use.
    "free_air_anomaly",
    # Second result, without the slab of rock.
    "bouguer_anomaly",
]


# An invented loop covers cases that the example does not, such as midnight and the far north.
def invented(rng: np.random.Generator) -> pd.DataFrame:
    """Return one loop with random places, times and readings that the package accepts."""
    # Three to nine readings, the last one back at the base.
    size = int(rng.integers(3, 10))
    # The base can be anywhere except at the very poles.
    lat, lon = rng.uniform(-85, 85), rng.uniform(-175, 175)
    # Steps of up to four hours make many loops cross midnight.
    minutes = np.concatenate([[0], np.cumsum(rng.integers(5, 240, size - 1))])
    # Any minute of a century, because the tide depends on the date.
    start = pd.Timestamp("1960-01-01") + pd.Timedelta(minutes=int(rng.integers(0, 36_525 * 1440)))
    # One value per station; the last row becomes the base again below.
    data = pd.DataFrame({"station": [*range(1, size), 1]})
    # ISO text is the format that the example file uses.
    data["local_time"] = [str(start + pd.Timedelta(minutes=int(m))) for m in minutes]
    # Counter values stay under 7000, where every table has a measured factor.
    counter = rng.uniform(5, 6990, size)
    # Three readings that differ by hundredths, as in the field.
    for name in ("reading_1", "reading_2", "reading_3"):
        # Two decimals, because the dial shows no more.
        data[name] = np.round(counter + rng.normal(0, 0.01, size), 2)
    # A tripod is never higher than half a metre.
    data["instrument_height_m"] = np.round(rng.uniform(0, 0.5, size), 3)
    # Stations stay within about 200 km of the base.
    data["latitude"] = np.round(lat + rng.uniform(-2, 2, size), 5)
    # The same spread to the east and to the west.
    data["longitude"] = np.round(lon + rng.uniform(-2, 2, size), 5)
    # From below sea level to the high Andes.
    data["altitude_m"] = np.round(rng.uniform(-400, 5000, size), 2)
    # The closing row is the same mark on the ground as the first one.
    for name in ("latitude", "longitude", "altitude_m"):
        # Copy the place, but not the time or the reading.
        data[name] = [*data[name][:-1], data[name][0]]
    # Ready for the package.
    return data


# The file is written in one go, so it can never hold two versions at once.
def main() -> None:
    """Write the golden file."""
    # All random numbers come from this generator, in a fixed order.
    rng = np.random.default_rng(SEED)
    # Inputs and outputs are stored together, so the test needs no generator.
    surveys: list[dict[str, object]] = []
    # The example survey has the parameters of the README.
    example = pd.read_csv(ROOT / "examples" / "survey.csv")
    # Name, table and parameters of each case; the example comes first.
    cases = [(example, Survey("965", 978789.852, -3.0))]
    # Four loops per meter, so that every calibration table is used.
    for meter in METERS * 4:
        # The table of this case.
        data = invented(rng)
        # Real offsets follow the longitude, in steps of half an hour.
        offset = float(np.clip(round(data["longitude"][0] / 7.5) / 2, -12, 14))
        # Any base value and density inside the range found on Earth.
        base, density = round(rng.uniform(976500, 983200), 3), round(rng.uniform(1.0, 3.3), 2)
        # The ellipsoid changes from case to case.
        cases.append((data, Survey(meter, base, offset, density, str(rng.choice(ELLIPSOIDS)))))
    # Run each case once.
    for data, survey in cases:
        # The code being frozen.
        result = reduce_survey(data, survey)[NUMBERS]
        # Everything that the test needs to repeat the case, as plain lists for JSON.
        surveys.append({"survey": vars(survey), "data": data.to_dict("list"), "result": result.to_dict("list")})
    # The tide alone, on many places and dates.
    size = 400
    # Seconds since 1970, from 1930 to 2079.
    seconds = rng.integers(-1_262_304_000, 3_471_292_800, size)
    # The four inputs of the tide.
    points = {
        # Latitudes from pole to pole.
        "latitude": np.round(rng.uniform(-90, 90, size), 4).tolist(),
        # All longitudes, positive to the east.
        "longitude": np.round(rng.uniform(-180, 180, size), 4).tolist(),
        # Heights in metres.
        "altitude_m": np.round(rng.uniform(-400, 8000, size), 1).tolist(),
        # ISO text keeps the seconds readable.
        "utc": [str(pd.Timestamp(int(value), unit="s")) for value in seconds],
    }
    # The function wants real timestamps.
    utc = pd.Series(pd.to_datetime(points["utc"]))
    # The code being frozen, called with arrays.
    tide = tide_mgal(points["latitude"], points["longitude"], points["altitude_m"], utc)
    # Every half degree from pole to pole.
    latitude = np.arange(-90, 90.5, 0.5)
    # One list per formula.
    normal = {name: normal_gravity(latitude, name).tolist() for name in ELLIPSOIDS}
    # Join the three parts.
    golden = {
        # Whole reductions, input and output.
        "surveys": surveys,
        # Tide by itself.
        "tide": {**points, "tide": tide.tolist()},
        # Normal gravity by itself.
        "normal": {"latitude": latitude.tolist(), **normal},
    }
    # No spaces, because the file is for the test and not for reading.
    text = json.dumps(golden, separators=(",", ":"))
    # A final newline, as text files should end.
    (ROOT / "tests" / "data" / "golden.json").write_text(text + "\n", encoding="utf-8")


# Runs only as a script, never on import.
if __name__ == "__main__":
    # Writes the file and says nothing.
    main()
