-- ============================================================================
-- Proyecto Final - Tópicos Especiales II
-- Sistema geoespacial para el monitoreo de incendios activos en Centroamérica
-- Fuente: NASA FIRMS (Fire Information for Resource Management System)
-- Script DDL - PostgreSQL + PostGIS
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE SCHEMA IF NOT EXISTS core;

-- ----------------------------------------------------------------------------
-- Catálogo de países (Centroamérica). Incluye geometría de polígono opcional
-- para futuras agregaciones espaciales (ej. incendios por país vía ST_Within).
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS core.country (
    country_code    CHAR(3)         PRIMARY KEY,       -- ISO 3166-1 alpha-3, ej. PAN, CRI, GTM
    country_name    VARCHAR(100)    NOT NULL,
    boundary        GEOMETRY(MULTIPOLYGON, 4326),       -- polígono del país (opcional, se puede cargar luego)
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------------------
-- Catálogo de sensores/satélites que reportan detecciones a FIRMS.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS core.sensor (
    sensor_id       SERIAL          PRIMARY KEY,
    source          VARCHAR(50)     NOT NULL UNIQUE,    -- ej. VIIRS_NOAA20_NRT, MODIS_NRT
    satellite       VARCHAR(50)     NOT NULL,           -- ej. N20, N21, Terra, Aqua
    sensor_name     VARCHAR(100)    NOT NULL,           -- ej. VIIRS, MODIS
    nominal_resolution_m INTEGER,                       -- resolución nominal del píxel (375m VIIRS, 1000m MODIS)
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------------------
-- Tabla central de hechos: detecciones de incendios (hotspots).
-- Un registro = una detección puntual reportada por un sensor en un instante.
-- Normalizada en 3FN: sensor y país se referencian por FK a sus catálogos.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS core.fire_detection (
    detection_id    BIGSERIAL       PRIMARY KEY,
    sensor_id       INTEGER         NOT NULL REFERENCES core.sensor(sensor_id),
    country_code    CHAR(3)         REFERENCES core.country(country_code),

    -- Coordenadas originales (se conservan por trazabilidad / auditoría)
    latitude        DOUBLE PRECISION NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude       DOUBLE PRECISION NOT NULL CHECK (longitude BETWEEN -180 AND 180),

    -- Columna espacial (GEOGRAPHY para cálculos de distancia en metros con ST_DWithin/ST_Distance)
    location        GEOGRAPHY(POINT, 4326) NOT NULL,

    acquired_at     TIMESTAMPTZ     NOT NULL,           -- fecha+hora de adquisición (acq_date + acq_time combinados)
    frp             NUMERIC(8,2),                       -- Fire Radiative Power (MW) - intensidad del incendio
    bright_ti4      NUMERIC(6,2),                        -- temperatura de brillo canal I4/banda 21 (Kelvin)
    bright_ti5      NUMERIC(6,2),                        -- temperatura de brillo canal I5/banda 31 (Kelvin)
    scan            NUMERIC(5,2),                        -- tamaño de píxel en dirección scan (km)
    track           NUMERIC(5,2),                        -- tamaño de píxel en dirección track (km)
    confidence      VARCHAR(10),                         -- 'low' | 'nominal' | 'high' (VIIRS) o 0-100 (MODIS, se normaliza a texto)
    daynight        CHAR(1),                              -- 'D' día / 'N' noche
    version         VARCHAR(10),                          -- versión del producto FIRMS

    source_row_hash VARCHAR(64)     UNIQUE,               -- hash de deduplicación (sensor+lat+lon+acquired_at)
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT now()
);

-- Índices para acelerar consultas típicas del backend (filtrado y orden por fecha, país, y espacial)
CREATE INDEX IF NOT EXISTS idx_fire_detection_location   ON core.fire_detection USING GIST (location);
CREATE INDEX IF NOT EXISTS idx_fire_detection_acquired_at ON core.fire_detection (acquired_at DESC);
CREATE INDEX IF NOT EXISTS idx_fire_detection_country     ON core.fire_detection (country_code);
CREATE INDEX IF NOT EXISTS idx_fire_detection_sensor      ON core.fire_detection (sensor_id);

-- ----------------------------------------------------------------------------
-- Vista curada consumida por la capa de API (FastAPI).
-- Desnormaliza sensor y país para simplificar las consultas del backend.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW core.v_fire_detection_api AS
SELECT
    fd.detection_id,
    s.source,
    s.satellite,
    fd.country_code,
    c.country_name AS country,
    fd.acquired_at,
    fd.latitude,
    fd.longitude,
    fd.frp,
    fd.confidence,
    fd.daynight
FROM core.fire_detection fd
JOIN core.sensor  s ON s.sensor_id = fd.sensor_id
LEFT JOIN core.country c ON c.country_code = fd.country_code;

-- ----------------------------------------------------------------------------
-- Datos semilla del catálogo de países (Centroamérica)
-- ----------------------------------------------------------------------------
INSERT INTO core.country (country_code, country_name) VALUES
    ('GTM', 'Guatemala'),
    ('BLZ', 'Belice'),
    ('HND', 'Honduras'),
    ('SLV', 'El Salvador'),
    ('NIC', 'Nicaragua'),
    ('CRI', 'Costa Rica'),
    ('PAN', 'Panamá')
ON CONFLICT (country_code) DO NOTHING;

-- Datos semilla del catálogo de sensores (fuentes soportadas por la ingesta)
INSERT INTO core.sensor (source, satellite, sensor_name, nominal_resolution_m) VALUES
    ('VIIRS_NOAA20_NRT', 'N20', 'VIIRS', 375),
    ('VIIRS_NOAA21_NRT', 'N21', 'VIIRS', 375),
    ('VIIRS_SNPP_NRT',   'SNPP', 'VIIRS', 375),
    ('MODIS_NRT',        'Terra/Aqua', 'MODIS', 1000)
ON CONFLICT (source) DO NOTHING;
