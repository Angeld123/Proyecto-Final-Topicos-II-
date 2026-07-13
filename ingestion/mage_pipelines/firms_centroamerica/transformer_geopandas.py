"""
Bloque de PROCESAMIENTO (Mage AI - transformer)
Pipeline: firms_centroamerica

Limpia el CSV crudo de NASA FIRMS, asigna país por bounding box (point-in-box)
y calcula el hash de deduplicación usado como UNIQUE key en core.fire_detection.

Nota: la construcción de geometría (ST_GeomFromText) se hace directamente en
el bloque data_exporter, a partir de latitude/longitude, para evitar
problemas de serialización de GeoDataFrame en la vista previa de Mage.
"""
import hashlib
import pandas as pd

# Mapeo simple lat/lon -> país por bounding boxes aproximados.
# En producción esto se reemplaza por un JOIN espacial contra core.country.boundary
# (ST_Within) una vez cargados los polígonos reales (ej. Natural Earth admin-0).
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
    for code, (w, s, e, n) in COUNTRY_BBOXES.items():
        if w <= lon <= e and s <= lat <= n:
            return code
    return None


def _row_hash(source: str, lat: float, lon: float, acquired_at: str) -> str:
    raw = f"{source}|{lat:.5f}|{lon:.5f}|{acquired_at}"
    return hashlib.sha256(raw.encode()).hexdigest()


def transform(df: pd.DataFrame, *args, **kwargs) -> pd.DataFrame:
    df = df.copy()

    # FIRMS entrega acq_date (YYYY-MM-DD) y acq_time (HHMM) por separado
    df["acquired_at"] = pd.to_datetime(
        df["acq_date"] + " " + df["acq_time"].astype(str).str.zfill(4),
        format="%Y-%m-%d %H%M",
        utc=True,
    )

    # Normalizar columna de confianza: VIIRS usa texto (l/n/h), MODIS usa 0-100
    conf_map = {"l": "low", "n": "nominal", "h": "high"}
    df["confidence"] = df["confidence"].astype(str).str.lower().map(conf_map).fillna(df["confidence"])

    df["country_code"] = df.apply(lambda r: _assign_country(r["longitude"], r["latitude"]), axis=1)

    # Descarta detecciones fuera del área de interés (fuera de los 7 países)
    df = df[df["country_code"].notna()].reset_index(drop=True)

    df["source_row_hash"] = df.apply(
        lambda r: _row_hash(r["source"], r["latitude"], r["longitude"], str(r["acquired_at"])),
        axis=1,
    )

    return df
