import os

import pandas as pd
from pandas import DataFrame

if "data_loader" not in globals():
    from mage_ai.data_preparation.decorators import data_loader
if "test" not in globals():
    from mage_ai.data_preparation.decorators import test


CENTROAMERICA_BBOX = "-92.5,7.0,-77.0,18.6"
SOURCE = "VIIRS_NOAA20_NRT"
DAY_RANGE = 5


@data_loader
def load_data(*args, **kwargs) -> DataFrame:
    map_key = os.environ.get("FIRMS_MAP_KEY")
    if not map_key:
        raise RuntimeError("Falta la variable de entorno FIRMS_MAP_KEY.")

    url = (
        "https://firms.modaps.eosdis.nasa.gov/api/area/csv/"
        f"{map_key}/{SOURCE}/{CENTROAMERICA_BBOX}/{DAY_RANGE}"
    )

    df = pd.read_csv(url)
    df["source"] = SOURCE
    return df


@test
def test_output(df) -> None:
    assert df is not None, "La salida del data loader esta vacia."
