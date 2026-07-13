"""
API - Sistema geoespacial de monitoreo de incendios en Centroamérica
Proyecto Final - Tópicos Especiales II

Expone la vista curada core.v_fire_detection_api sobre FastAPI.
Documentación interactiva disponible en /docs (Swagger).
"""
import os
from datetime import datetime
from typing import Optional

import psycopg2
from fastapi import FastAPI, HTTPException, Query
from psycopg2.extras import RealDictCursor

DB_DSN = os.environ.get(
    "POSTGRES_DSN",
    "host=db port=5432 dbname=firms user=firms_user password=firms_pass",
)

app = FastAPI(
    title="API de Incendios Activos - Centroamérica",
    description="Detecciones satelitales NASA FIRMS expuestas vía FastAPI sobre PostgreSQL/PostGIS.",
    version="1.0.0",
)


def get_db_connection():
    return psycopg2.connect(DB_DSN)


SQL_DETECCIONES_RECIENTES = """
    SELECT detection_id, source, satellite, country_code, country,
           acquired_at, latitude, longitude, frp, confidence
    FROM core.v_fire_detection_api
    WHERE (%s IS NULL OR country_code = UPPER(%s))
    ORDER BY acquired_at DESC
    LIMIT %s;
"""

SQL_DETECCIONES_CERCANAS = """
    SELECT v.detection_id, v.source, v.satellite, v.country_code, v.country,
           v.acquired_at, v.latitude, v.longitude, v.frp,
           ROUND(ST_Distance(
               f.location,
               ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
           )::numeric, 2) AS distance_m
    FROM core.v_fire_detection_api v
    JOIN core.fire_detection f USING (detection_id)
    WHERE ST_DWithin(
        f.location,
        ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
        %s
    )
    ORDER BY distance_m ASC, v.acquired_at DESC;
"""

SQL_RESUMEN_PAIS = """
    SELECT country_code, country, COUNT(*) AS total_detecciones,
           ROUND(AVG(frp)::numeric, 2) AS frp_promedio,
           MAX(acquired_at) AS ultima_deteccion
    FROM core.v_fire_detection_api
    WHERE acquired_at >= now() - (%s || ' hours')::interval
    GROUP BY country_code, country
    ORDER BY total_detecciones DESC;
"""


@app.get("/health")
def health():
    """Chequeo de vida del servicio y conexión a la base de datos."""
    try:
        conn = get_db_connection()
        conn.close()
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"DB no disponible: {e}")


@app.get("/detecciones-recientes")
def detecciones_recientes(
    country_code: Optional[str] = Query(None, description="Código ISO-3 del país, ej. PAN"),
    limit: int = Query(20, ge=1, le=500),
):
    """Detecciones de incendios más recientes, opcionalmente filtradas por país."""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    cursor.execute(SQL_DETECCIONES_RECIENTES, (country_code, country_code, limit))
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data


@app.get("/detecciones-cercanas")
def detecciones_cercanas(
    longitude: float,
    latitude: float,
    radius_m: int = Query(50000, ge=100, le=500000),
):
    """Detecciones dentro de un radio (metros) alrededor de una coordenada."""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    cursor.execute(
        SQL_DETECCIONES_CERCANAS,
        (longitude, latitude, longitude, latitude, radius_m),
    )
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data


@app.get("/resumen-por-pais")
def resumen_por_pais(
    hours: int = Query(24, ge=1, le=720, description="Ventana de tiempo hacia atrás, en horas"),
):
    """Conteo de detecciones y FRP promedio por país en las últimas N horas (para el dashboard)."""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    cursor.execute(SQL_RESUMEN_PAIS, (str(hours),))
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data
