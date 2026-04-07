"""Generate a single CSV with all unique places (deduplicated by codigo_centro_poblado)."""

import glob
import os

import pandas as pd

FILES_DIR = os.path.join(os.path.dirname(__file__), "../danecode/files/centros_poblados")
OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "../danecode/files/places.csv")


def main():
    csv_files = sorted(glob.glob(os.path.join(FILES_DIR, "*.csv")))
    frames = [pd.read_csv(f, converters={"codigo_departamento": str, "codigo_municipio": str, "codigo_centro_poblado": str}) for f in csv_files]

    combined = pd.concat(frames, ignore_index=True)
    total = len(combined)

    deduplicated = combined.drop_duplicates(subset="codigo_centro_poblado", keep="first")
    unique = len(deduplicated)

    deduplicated["tipo"] = deduplicated["tipo"].replace({"CM": "Cabecera Municipal", "CP": "Centro Poblado"})
    deduplicated["ciudad_departamento"] = deduplicated["nombre_municipio"] + "," + deduplicated["nombre_departamento"]

    deduplicated.to_csv(OUTPUT_FILE, index=False)
    print(f"Total rows: {total}")
    print(f"Unique places: {unique}")
    print(f"Duplicates removed: {total - unique}")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
