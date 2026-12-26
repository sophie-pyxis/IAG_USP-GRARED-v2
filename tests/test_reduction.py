from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from grared import Survey, reduce_survey
from grared.reduction import normal_gravity

SURVEY = Survey(meter="965", base_gravity_mgal=978789.852, utc_offset_hours=-3)
# Columns published with the first version of GRARED for the same survey.
FIRST_VERSION = {
    "reading_mgal": [
        2405.117, 2216.206, 2034.520, 1940.765, 1778.172, 1940.664, 2034.641, 2216.290, 2405.147,
    ],
    "tide": [-0.045, 0.011, 0.036, 0.048, 0.069, 0.088, 0.099, 0.110, 0.080],
    "drift": [0.0, 0.051, 0.063, 0.069, 0.079, 0.090, 0.098, 0.110, 0.155],
    "observed_gravity": [
        978789.852, 978600.946, 978419.275, 978325.525, 978162.943, 978325.442, 978419.423,
        978601.070, 978789.852,
    ],
}  # fmt: skip


@pytest.fixture
def data():
    return pd.read_csv(Path(__file__).parents[1] / "examples" / "survey.csv")


def test_matches_the_first_version(data):
    result = reduce_survey(data, SURVEY)
    for column, expected in FIRST_VERSION.items():
        np.testing.assert_allclose(result[column], expected, atol=0.0021, err_msg=column)


def test_normal_gravity_at_the_equator_and_the_pole():
    np.testing.assert_allclose(
        normal_gravity(np.array([0.0, 90.0]), "WGS84"), [978032.677, 983218.637], atol=0.01
    )
    models = [normal_gravity(np.array([-22.9]), m)[0] for m in ("GRS67", "GRS80", "WGS84")]
    assert max(models) - min(models) < 2


def test_anomalies_are_physically_plausible(data):
    result = reduce_survey(data, SURVEY)
    assert result["bouguer_anomaly"].abs().max() < 200


def test_repeated_stations_agree(data):
    result = reduce_survey(data, SURVEY)
    spread = result.groupby("station")["observed_gravity"].agg(np.ptp)
    assert spread.max() < 0.2


def test_a_survey_can_cross_midnight(data):
    shifted = data.assign(local_time=pd.to_datetime(data["local_time"]) + pd.Timedelta(hours=8))
    drift = reduce_survey(shifted, SURVEY)["drift"]
    assert drift.abs().is_monotonic_increasing


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d.iloc[:-1], "base station"),
        (lambda d: d.iloc[[0, 2, 1, 8]], "time order"),
        (lambda d: d.drop(columns="altitude_m"), "missing columns"),
        (lambda d: d.assign(reading_1=99999), "calibration range"),
    ],
)
def test_bad_surveys_are_refused(data, change, message):
    with pytest.raises(ValueError, match=message):
        reduce_survey(change(data), SURVEY)
