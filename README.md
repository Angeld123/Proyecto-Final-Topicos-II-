# Sistema Geoespacial de Monitoreo de Incendios Activos en Centroamerica

Proyecto Final - Topicos Especiales II  
Fuente de datos: [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/) (VIIRS)

## Arquitectura

```text
NASA FIRMS API -> Mage AI (ingesta) -> GeoPandas (procesamiento) -> PostgreSQL/PostGIS (almacenamiento) -> FastAPI (backend) -> Streamlit (consumo)
```

Ver `docs/arquitectura.drawio` y `docs/erd.drawio` en https://app.diagrams.net.

## Estructura del repositorio

```text
db/init/01_ddl.sql        -> DDL PostgreSQL/PostGIS
ingestion/mage_pipelines/ -> Pipeline Mage AI
api/                      -> Backend FastAPI
dashboard/                -> Frontend Streamlit
docs/                     -> Documento tecnico y diagramas
```

## Como ejecutar

1. Copiar `.env.example` a `.env` y agregar `FIRMS_MAP_KEY`.
2. Levantar el stack:

   ```bash
   docker compose up --build
   ```

3. Servicios disponibles:

   - API / Swagger: http://localhost:8000/docs
   - Dashboard: http://localhost:8501
   - Mage AI: http://localhost:6789
   - PostgreSQL/PostGIS: localhost:5432, db=`firms`, user=`firms_user`

4. En Mage AI, abrir el pipeline `firms_centroamerica` y ejecutarlo manualmente la primera vez, o esperar el trigger `@hourly`.

## Verificacion rapida

1. Cargar datos una vez desde NASA FIRMS:

   ```bash
   docker compose run --rm ingest-once
   ```

2. Verificar la API:

   ```bash
   curl http://localhost:8000/health
   curl "http://localhost:8000/detecciones-recientes?country_code=PAN&limit=5"
   curl "http://localhost:8000/resumen-por-pais?hours=168"
   ```

3. Abrir Swagger y el dashboard:

   - http://localhost:8000/docs
   - http://localhost:8501

## Endpoints principales

| Metodo | Ruta | Descripcion |
|---|---|---|
| GET | `/detecciones-recientes` | Ultimas detecciones, filtrable por `country_code` |
| GET | `/detecciones-cercanas` | Detecciones dentro de un radio en metros |
| GET | `/resumen-por-pais` | Conteo y FRP promedio por pais |
| GET | `/health` | Estado del servicio y conexion a BD |
