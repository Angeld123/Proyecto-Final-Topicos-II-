from mage_pipelines.firms_centroamerica.data_loader_firms import load_data
from mage_pipelines.firms_centroamerica.transformer_geopandas import transform
from mage_pipelines.firms_centroamerica.data_exporter_postgis import export_data


def main():
    raw = load_data()
    print(f"Filas descargadas desde NASA FIRMS: {len(raw)}")

    clean = transform(raw)
    print(f"Filas despues de transformacion para Centroamerica: {len(clean)}")

    export_data(clean)


if __name__ == "__main__":
    main()
