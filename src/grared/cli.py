"""Command line: grared survey.csv --meter 965 --base-gravity 978789.852 --utc-offset -3"""

from __future__ import annotations

import argparse

import pandas as pd

from .reduction import Survey, reduce_survey


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey")
    parser.add_argument("--meter", required=True, help="serial number of the gravity meter")
    parser.add_argument("--base-gravity", type=float, required=True, help="absolute value, mGal")
    parser.add_argument("--utc-offset", type=float, required=True, help="hours, e.g. -3")
    parser.add_argument("--density", type=float, default=2.67, help="g/cm3")
    parser.add_argument("--ellipsoid", default="WGS84", choices=["GRS67", "GRS80", "WGS84"])
    parser.add_argument("--output", help="CSV file; without it the table is printed")
    a = parser.parse_args()
    survey = Survey(a.meter, a.base_gravity, a.utc_offset, a.density, a.ellipsoid)
    result = reduce_survey(pd.read_csv(a.survey), survey)
    numbers = result.select_dtypes("number").columns.drop("station", errors="ignore")
    result[numbers] = result[numbers].round(4)
    if a.output:
        result.to_csv(a.output, index=False)
    else:
        print(result.to_string(index=False))


if __name__ == "__main__":
    main()
