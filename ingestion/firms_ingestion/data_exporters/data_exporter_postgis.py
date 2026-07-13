import os

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

if "data_exporter" not in globals():
    from mage_ai.data_preparation.decorators import data_exporter


DB_DSN = os.environ.get(
    "POSTGRES_DSN",
    "host=db port=5432 dbname=firms user=firms_user password=firms_pass",
)

SENSOR_LOOKUP_SQL = "SELECT source, sensor_id FROM core.sensor"

INSERT_SQL = """
INSERT INTO core.fire_detection (
    sensor_id, country_code, latitude, longitude, location,
    acquired_at, frp, bright_ti4, bright_ti5, scan, track,
    confidence, daynight, version, source_row_hash
) VALUES %s
ON CONFLICT (source_row_hash) DO NOTHING;
"""


@data_exporter
def export_data(df: pd.DataFrame, *args, **kwargs) -> None:
    conn = psycopg2.connect(DB_DSN)
    try:
        with conn.cursor() as cur:
            cur.execute(SENSOR_LOOKUP_SQL)
            sensor_map = dict(cur.fetchall())

        rows = []
        for _, row in df.iterrows():
            sensor_id = sensor_map.get(row["source"])
            if sensor_id is None:
                continue

            rows.append(
                (
                    sensor_id,
                    row["country_code"],
                    float(row["latitude"]),
                    float(row["longitude"]),
                    f"POINT({row['longitude']} {row['latitude']})",
                    row["acquired_at"],
                    row.get("frp"),
                    row.get("bright_ti4"),
                    row.get("bright_ti5"),
                    row.get("scan"),
                    row.get("track"),
                    row.get("confidence"),
                    row.get("daynight"),
                    row.get("version"),
                    row["source_row_hash"],
                )
            )

        if not rows:
            print("Sin filas nuevas para insertar.")
            return

        with conn.cursor() as cur:
            execute_values(
                cur,
                INSERT_SQL,
                rows,
                template=(
                    "(%s,%s,%s,%s,"
                    "ST_SetSRID(ST_GeomFromText(%s),4326)::geography,"
                    "%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
                ),
            )

        conn.commit()
        print(f"Insertadas {len(rows)} detecciones nuevas.")
    finally:
        conn.close()
