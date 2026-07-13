import hashlib

import pandas as pd
from pandas import DataFrame

if "transformer" not in globals():
    from mage_ai.data_preparation.decorators import transformer
if "test" not in globals():
    from mage_ai.data_preparation.decorators import test


COUNTRY_BBOXES = {
    "GTM": (-92.3, 13.7, -88.2, 17.9),
    "BLZ": (-89.3, 15.9, -87.5, 18.5),
    "HND": (-89.4, 12.9, -83.1, 16.5),
    "SLV": (-90.2, 13.1, -87.6, 14.5),
    "NIC": (-87.7, 10.7, -83.1, 15.0),
    "CRI": (-85.9, 8.0, -82.5, 11.2),
    "PAN": (-83.1, 7.0, -77.1, 9.7),
}


def _assign_country(lon: float, lat: float) -> str | None:
    for code, (west, south, east, north) in COUNTRY_BBOXES.items():
        if west <= lon <= east and south <= lat <= north:
            return code
    return None


def _row_hash(source: str, lat: float, lon: float, acquired_at: str) -> str:
    raw = f"{source}|{lat:.5f}|{lon:.5f}|{acquired_at}"
    return hashlib.sha256(raw.encode()).hexdigest()


@transformer
def transform(df: DataFrame, *args, **kwargs) -> DataFrame:
    df = df.copy()

    df["acquired_at"] = pd.to_datetime(
        df["acq_date"] + " " + df["acq_time"].astype(str).str.zfill(4),
        format="%Y-%m-%d %H%M",
        utc=True,
    )

    conf_map = {"l": "low", "n": "nominal", "h": "high"}
    df["confidence"] = (
        df["confidence"].astype(str).str.lower().map(conf_map).fillna(df["confidence"])
    )

    df["country_code"] = df.apply(
        lambda row: _assign_country(row["longitude"], row["latitude"]),
        axis=1,
    )
    df = df[df["country_code"].notna()].reset_index(drop=True)

    df["source_row_hash"] = df.apply(
        lambda row: _row_hash(
            row["source"],
            row["latitude"],
            row["longitude"],
            str(row["acquired_at"]),
        ),
        axis=1,
    )

    return df


@test
def test_output(df) -> None:
    assert df is not None, "La salida del transformer esta vacia."
