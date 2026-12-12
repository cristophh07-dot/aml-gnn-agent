"""Convierte los archivos crudos de Kaggle a Parquet limpio.

- Transacciones: CSV de ~5 M filas -> Parquet con nombres de columna en snake_case,
  timestamp como fecha y un ID único por cuenta (banco + cuenta).
- Patrones: el TXT con los intentos de lavado agrupados por tipología -> Parquet
  con una fila por transacción y su tipología (fan-in, ciclo, etc.).

Uso:
  python -m src.data.load
"""
import argparse
import re

import duckdb
import pandas as pd

from src.config import (PROCESSED_DIR, VARIANT, patterns_parquet, patterns_txt,
                        trans_csv, trans_parquet)

# El CSV trae dos columnas llamadas "Account" (origen y destino), por eso
# leemos por posición y asignamos nombres propios.
RAW_COLUMNS = {
    "ts_raw": "VARCHAR",
    "from_bank": "VARCHAR",
    "from_account": "VARCHAR",
    "to_bank": "VARCHAR",
    "to_account": "VARCHAR",
    "amount_received": "DOUBLE",
    "receiving_currency": "VARCHAR",
    "amount_paid": "DOUBLE",
    "payment_currency": "VARCHAR",
    "payment_format": "VARCHAR",
    "is_laundering": "INTEGER",
}

TS_FORMATS = ["%Y/%m/%d %H:%M", "%Y/%m/%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"]


def _ts_expr(col: str) -> str:
    tries = ", ".join(f"try_strptime({col}, '{f}')" for f in TS_FORMATS)
    return f"coalesce({tries})"


def build_transactions(variant: str = VARIANT) -> None:
    src, dst = trans_csv(variant), trans_parquet(variant)
    if not src.exists():
        raise FileNotFoundError(f"No existe {src}. Corre primero: python -m src.data.download")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()
    header = con.execute(f"SELECT * FROM read_csv('{src}', header=false) LIMIT 1").fetchone()
    print("Encabezado original:", header)
    if len(header) != len(RAW_COLUMNS):
        raise ValueError(f"Esperaba {len(RAW_COLUMNS)} columnas y el archivo tiene {len(header)}")

    columns = "{" + ", ".join(f"'{k}': '{v}'" for k, v in RAW_COLUMNS.items()) + "}"
    con.execute(f"""
        COPY (
            SELECT
                row_number() OVER () - 1           AS tx_id,
                {_ts_expr('ts_raw')}               AS ts,
                from_bank, from_account,
                from_bank || '_' || from_account   AS src,
                to_bank, to_account,
                to_bank || '_' || to_account       AS dst,
                amount_received, receiving_currency,
                amount_paid, payment_currency,
                payment_format,
                is_laundering
            FROM read_csv('{src}', header=true, columns={columns})
        ) TO '{dst}' (FORMAT parquet)
    """)

    resumen = con.execute(f"""
        SELECT count(*) AS transacciones,
               (SELECT count(*) FROM (SELECT src FROM '{dst}' UNION SELECT dst FROM '{dst}')) AS cuentas,
               avg(is_laundering) * 100 AS pct_lavado,
               min(ts) AS desde, max(ts) AS hasta,
               count(*) FILTER (WHERE ts IS NULL) AS ts_sin_parsear
        FROM '{dst}'
    """).df()
    print(resumen.T.to_string(header=False))
    if resumen.loc[0, "ts_sin_parsear"] > 0:
        print("OJO: hay timestamps que no se pudieron leer; revisa TS_FORMATS.")
    print(f"Guardado: {dst}")


def parse_patterns(variant: str = VARIANT) -> pd.DataFrame:
    """Lee bloques del tipo:

        BEGIN LAUNDERING ATTEMPT - FAN-OUT:  Max 16-degree Fan-Out
        2022/09/01 00:06,021174,800737690,012,80011F990,2848.96,Euro,2848.96,Euro,ACH,1
        ...
        END LAUNDERING ATTEMPT - FAN-OUT
    """
    src = patterns_txt(variant)
    if not src.exists():
        raise FileNotFoundError(f"No existe {src}")

    rows, attempt_id, pattern, detail = [], -1, None, None
    begin = re.compile(r"BEGIN LAUNDERING ATTEMPT\s*-\s*([^:]+?)\s*(?::\s*(.*))?$")
    for line in src.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        m = begin.match(line)
        if m:
            attempt_id += 1
            pattern, detail = m.group(1).strip(), (m.group(2) or "").strip()
            continue
        if line.startswith("END LAUNDERING ATTEMPT"):
            pattern, detail = None, None
            continue
        if pattern is not None:
            parts = line.split(",")
            if len(parts) >= 10:
                rows.append([attempt_id, pattern, detail, *parts[:10]])

    cols = ["attempt_id", "pattern", "pattern_detail", "ts_raw", "from_bank", "from_account",
            "to_bank", "to_account", "amount_received", "receiving_currency",
            "amount_paid", "payment_currency", "payment_format"]
    df = pd.DataFrame(rows, columns=cols)
    df["src"] = df["from_bank"] + "_" + df["from_account"]
    df["dst"] = df["to_bank"] + "_" + df["to_account"]
    df["amount_paid"] = pd.to_numeric(df["amount_paid"])
    df["ts"] = pd.to_datetime(df["ts_raw"], format="mixed")
    return df


def build_patterns(variant: str = VARIANT) -> None:
    df = parse_patterns(variant)
    df.to_parquet(patterns_parquet(variant), index=False)
    print(f"{df['attempt_id'].nunique()} intentos de lavado, {len(df)} transacciones")
    print(df.groupby("pattern")["attempt_id"].nunique().sort_values(ascending=False).to_string())
    print(f"Guardado: {patterns_parquet(variant)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--variant", default=VARIANT)
    args = parser.parse_args()
    build_transactions(args.variant)
    try:
        build_patterns(args.variant)
    except FileNotFoundError as e:
        print(f"(Sin archivo de patrones: {e})")
