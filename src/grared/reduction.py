"""From meter readings to free-air and simple Bouguer anomalies. Every value is in mGal."""

from __future__ import annotations

from dataclasses import dataclass
from importlib.resources import files

import numpy as np
import pandas as pd

from .tide import tide_mgal

FREE_AIR = 0.308596  # mGal per metre
BOUGUER = 0.04192  # mGal per metre and per g/cm3
READINGS = ["reading_1", "reading_2", "reading_3"]
REQUIRED = [
    "station",
    "local_time",
    *READINGS,
    "instrument_height_m",
    "latitude",
    "longitude",
    "altitude_m",
]


@dataclass(frozen=True)
class Survey:
    """One loop: it starts and ends at the same base station."""

    meter: str
    base_gravity_mgal: float
    utc_offset_hours: float
    density: float = 2.67
    ellipsoid: str = "WGS84"


def normal_gravity(latitude: np.ndarray, ellipsoid: str) -> np.ndarray:
    lat = np.radians(latitude)
    s, s2 = np.sin(lat) ** 2, np.sin(2 * lat) ** 2
    if ellipsoid == "GRS67":
        return 978031.8 * (1 + 0.0053024 * s - 0.0000059 * s2)
    if ellipsoid == "GRS80":
        return 978032.7 * (1 + 0.0053024 * s - 0.0000058 * s2)
    if ellipsoid == "WGS84":
        return 978032.67714 * (1 + 0.00193185138639 * s) / np.sqrt(1 - 0.00669437999013 * s)
    raise ValueError(f"unknown ellipsoid '{ellipsoid}': use GRS67, GRS80 or WGS84")


def to_mgal(counter: pd.Series, meter: str) -> np.ndarray:
    with files("grared").joinpath("data/calibration.csv").open(encoding="utf-8") as handle:
        table = pd.read_csv(handle, dtype={"meter": str}).query("meter == @meter")
    if table.empty:
        raise ValueError(f"no calibration table for meter '{meter}'")
    steps = table["counter"].to_numpy()
    if counter.min() < steps[0] or counter.max() >= steps[-1] + 100:
        raise ValueError(f"a reading is outside the calibration range of meter '{meter}'")
    row = np.searchsorted(steps, counter, side="right") - 1
    base, factor = table["mgal"].to_numpy()[row], table["factor"].to_numpy()[row]
    return base + (counter.to_numpy() - steps[row]) * factor


def reduce_survey(data: pd.DataFrame, survey: Survey) -> pd.DataFrame:
    missing = [c for c in REQUIRED if c not in data]
    if missing:
        raise ValueError(f"missing columns: {missing}")
    if data[REQUIRED].isna().any(axis=None):
        raise ValueError("the survey has empty cells")
    if len(data) < 3 or data["station"].iloc[0] != data["station"].iloc[-1]:
        raise ValueError("the loop must return to its base station: drift cannot be solved")
    local = pd.to_datetime(data["local_time"])
    if not local.is_monotonic_increasing or local.iloc[0] == local.iloc[-1]:
        raise ValueError("readings must be in time order")

    out = data[["station", "latitude", "longitude", "altitude_m"]].copy()
    out["utc"] = local - pd.Timedelta(hours=survey.utc_offset_hours)
    out["reading_mgal"] = to_mgal(data[READINGS].mean(axis=1), survey.meter)
    out["tide"] = tide_mgal(out["latitude"], out["longitude"], out["altitude_m"], out["utc"])
    corrected = out["reading_mgal"] + FREE_AIR * data["instrument_height_m"] + out["tide"]
    elapsed = (out["utc"] - out["utc"].iloc[0]).dt.total_seconds()
    out["drift"] = (corrected.iloc[-1] - corrected.iloc[0]) * elapsed / elapsed.iloc[-1]
    relative = corrected - out["drift"]
    out["observed_gravity"] = survey.base_gravity_mgal + relative - relative.iloc[0]
    out["normal_gravity"] = normal_gravity(out["latitude"].to_numpy(), survey.ellipsoid)
    out["free_air_anomaly"] = (
        out["observed_gravity"] + FREE_AIR * out["altitude_m"] - out["normal_gravity"]
    )
    out["bouguer_anomaly"] = out["free_air_anomaly"] - BOUGUER * survey.density * out["altitude_m"]
    return out
