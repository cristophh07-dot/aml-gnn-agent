"""Descarga los archivos de una variante del dataset IBM AML desde Kaggle.

Requisitos (una sola vez):
  1. pip install kaggle
  2. En kaggle.com > Settings > API > "Create New Token" se descarga kaggle.json.
  3. Guárdalo en ~/.kaggle/kaggle.json (Windows: C:\\Users\\<tu_usuario>\\.kaggle\\kaggle.json).

Uso:
  python -m src.data.download              # HI-Small (por defecto)
  python -m src.data.download --variant LI-Small
"""
import argparse
import subprocess
import sys
import zipfile

from src.config import KAGGLE_DATASET, RAW_DIR, VARIANT


def download(variant: str) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for name in (f"{variant}_Trans.csv", f"{variant}_Patterns.txt"):
        if (RAW_DIR / name).exists():
            print(f"Ya existe: {name}")
            continue
        print(f"Descargando {name} ...")
        subprocess.run(
            ["kaggle", "datasets", "download", "-d", KAGGLE_DATASET,
             "-f", name, "-p", str(RAW_DIR)],
            check=True,
        )
        # Kaggle entrega los archivos grandes comprimidos
        zipped = RAW_DIR / f"{name}.zip"
        if zipped.exists():
            with zipfile.ZipFile(zipped) as z:
                z.extractall(RAW_DIR)
            zipped.unlink()
    print(f"Listo. Archivos en {RAW_DIR}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--variant", default=VARIANT)
    args = parser.parse_args()
    try:
        download(args.variant)
    except FileNotFoundError:
        sys.exit("No encontré el comando 'kaggle'. Instálalo con: pip install kaggle")
