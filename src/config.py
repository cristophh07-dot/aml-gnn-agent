"""Rutas y constantes del proyecto.

La carpeta de datos se puede cambiar con la variable de entorno AML_DATA_DIR
(útil en Kaggle o Colab, donde los datos viven en otra ruta).
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("AML_DATA_DIR", ROOT / "data"))
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

KAGGLE_DATASET = "ealtman2019/ibm-transactions-for-anti-money-laundering-aml"

# Variante con la que trabajamos primero (HI = más lavado, Small = 5 M de filas)
VARIANT = os.environ.get("AML_VARIANT", "HI-Small")


def trans_csv(variant: str = VARIANT) -> Path:
    return RAW_DIR / f"{variant}_Trans.csv"


def patterns_txt(variant: str = VARIANT) -> Path:
    return RAW_DIR / f"{variant}_Patterns.txt"


def trans_parquet(variant: str = VARIANT) -> Path:
    return PROCESSED_DIR / f"{variant}_trans.parquet"


def patterns_parquet(variant: str = VARIANT) -> Path:
    return PROCESSED_DIR / f"{variant}_patterns.parquet"
