"""
Bloque de CARGA (Mage AI - data_exporter)
Pipeline: firms_centroamerica

Inserta las detecciones procesadas en core.fire_detection.
Usa UPSERT (ON CONFLICT DO NOTHING) sobre source_row_hash para que las
ejecuciones repetidas del pipeline (ej. cada hora) no dupliquen registros.
"""
import os
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

DB_DSN = os.environ.get(
    "POSTGRES_DSN",
    "host=db port=5432 dbname=firms user=firms_user password=firms_pass",
)

# source -> sensor_id se resuelve contra core.sensor en tiempo de carga
SENSOR_LOOKUP_SQL = "SELECT source, sensor_id FROM core.sensor"

INSERT_SQL = """
INSERT INTO core.fire_detection (
    sensor_id, country_code, latitude, longitude, location,
    acquired_at, frp, bright_ti4, bright_ti5, scan, track,
    confidence, daynight, version, source_row_hash
) VALUES %s
ON CONFLICT (source_row_hash) DO NOTHING;
"""


def export_data(df: pd.DataFrame, *args, **kwargs) -> None:
    conn = psycopg2.connect(DB_DSN)
    try:
        with conn.cursor() as cur:
            cur.execute(SENSOR_LOOKUP_SQL)
            sensor_map = dict(cur.fetchall())

        rows = []
        for _, r in df.iterrows():
            sensor_id = sensor_map.get(r["source"])
            if sensor_id is None:
                continue  # fuente no catalogada, se descarta (o se podría auto-registrar)
            rows.append((
                sensor_id,
                r["country_code"],
                float(r["latitude"]),
                float(r["longitude"]),
                f"POINT({r['longitude']} {r['latitude']})",
                r["acquired_at"],
                r.get("frp"),
                r.get("bright_ti4"),
                r.get("bright_ti5"),
                r.get("scan"),
                r.get("track"),
                r.get("confidence"),
                r.get("daynight"),
                r.get("version"),
                r["source_row_hash"],
            ))

        if not rows:
            print("Sin filas nuevas para insertar.")
            return

        with conn.cursor() as cur:
            execute_values(
                cur,
                INSERT_SQL.replace("VALUES %s", "VALUES %s"),
                rows,
                template="(%s,%s,%s,%s,ST_SetSRID(ST_GeomFromText(%s),4326)::geography,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            )
        conn.commit()
        print(f"Insertadas {len(rows)} detecciones nuevas.")
    finally:
        conn.close()
