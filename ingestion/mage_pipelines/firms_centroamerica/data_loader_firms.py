"""
Bloque de INGESTA (Mage AI - data_loader)
Pipeline: firms_centroamerica

Descarga las detecciones activas de incendios de las últimas 24h reportadas
por NASA FIRMS (VIIRS NOAA-20) dentro del bounding box de Centroamérica.

Documentación API: https://firms.modaps.eosdis.nasa.gov/api/area/
Formato: /api/area/csv/[MAP_KEY]/[SOURCE]/[west,south,east,north]/[DAY_RANGE]

Requiere una variable de entorno FIRMS_MAP_KEY (MAP_KEY gratuito,
se obtiene en https://firms.modaps.eosdis.nasa.gov/api/map_key/).
"""
import os
import pandas as pd

# Bounding box aproximado de Centroamérica: west, south, east, north
CENTROAMERICA_BBOX = "-92.5,7.0,-77.0,18.6"

# Fuente satelital (se puede ampliar a varias fuentes concatenando llamadas)
SOURCE = "VIIRS_NOAA20_NRT"
DAY_RANGE = 5  # maximo permitido por NASA FIRMS Area API


def load_data(*args, **kwargs) -> pd.DataFrame:
    map_key = os.environ.get("FIRMS_MAP_KEY")
    if not map_key:
        raise RuntimeError(
            "Falta la variable de entorno FIRMS_MAP_KEY. "
            "Regístrate gratis en https://firms.modaps.eosdis.nasa.gov/api/map_key/"
        )

    url = (
        f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/"
        f"{map_key}/{SOURCE}/{CENTROAMERICA_BBOX}/{DAY_RANGE}"
    )

    df = pd.read_csv(url)
    df["source"] = SOURCE
    return df


if __name__ == "__main__":
    data = load_data()
    print(data.head())
    print(f"Filas descargadas: {len(data)}")
