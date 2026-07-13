"""
Dashboard - Sistema geoespacial de monitoreo de incendios en Centroamérica
Proyecto Final - Tópicos Especiales II

Capa de consumo: llama a la API FastAPI y visualiza las detecciones en un
mapa interactivo, con filtros por país y ventana de tiempo.
"""
import os
import requests
import pandas as pd
import streamlit as st
import pydeck as pdk

API_URL = os.environ.get("API_URL", "http://api:8000")

st.set_page_config(page_title="Incendios Activos - Centroamérica", layout="wide")
st.title("🔥 Monitoreo de Incendios Activos en Centroamérica")
st.caption("Fuente: NASA FIRMS (VIIRS) · Proyecto Final - Tópicos Especiales II")

PAISES = {
    "Todos": None, "Guatemala": "GTM", "Belice": "BLZ", "Honduras": "HND",
    "El Salvador": "SLV", "Nicaragua": "NIC", "Costa Rica": "CRI", "Panamá": "PAN",
}


def mostrar_tabla(df: pd.DataFrame) -> None:
    st.markdown(df.to_html(index=False, border=0), unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)
with col1:
    pais = st.selectbox("País", list(PAISES.keys()))
with col2:
    limite = st.slider("Máx. detecciones a mostrar", 10, 500, 100)
with col3:
    horas = st.slider("Ventana de tiempo (horas) para el resumen", 1, 168, 24)

try:
    pais_codigo = PAISES[pais]
    params = {"limit": limite}
    if pais_codigo:
        params["country_code"] = pais_codigo
    resp = requests.get(f"{API_URL}/detecciones-recientes", params=params, timeout=10)
    resp.raise_for_status()
    detecciones = pd.DataFrame(resp.json())
    if pais_codigo and not detecciones.empty:
        detecciones = detecciones[detecciones["country_code"] == pais_codigo].reset_index(drop=True)
except Exception as e:
    st.error(f"No se pudo conectar con la API ({API_URL}): {e}")
    detecciones = pd.DataFrame()

if not detecciones.empty:
    st.subheader(f"Detecciones ({len(detecciones)})")

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=detecciones,
        get_position="[longitude, latitude]",
        get_radius=4000,
        get_fill_color="[255, 90, 0, 160]",
        pickable=True,
    )
    view_state = pdk.ViewState(
        latitude=float(detecciones["latitude"].mean()),
        longitude=float(detecciones["longitude"].mean()),
        zoom=6 if pais != "Todos" else 4.3,
    )
    st.pydeck_chart(pdk.Deck(
        layers=[layer],
        initial_view_state=view_state,
        tooltip={"text": "{country}\nFRP: {frp} MW\n{acquired_at}"},
    ))

    mostrar_tabla(detecciones)
else:
    st.info("Sin detecciones para los filtros seleccionados (o la API/BD aún no tiene datos cargados).")

st.divider()
st.subheader("Resumen por país")
try:
    resp = requests.get(f"{API_URL}/resumen-por-pais", params={"hours": horas}, timeout=10)
    resp.raise_for_status()
    resumen = pd.DataFrame(resp.json())
    if not resumen.empty:
        st.bar_chart(resumen.set_index("country")["total_detecciones"])
        mostrar_tabla(resumen)
    else:
        st.info("Sin datos en la ventana de tiempo seleccionada.")
except Exception as e:
    st.warning(f"No se pudo cargar el resumen: {e}")
