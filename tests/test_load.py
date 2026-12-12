"""Pruebas del paso CSV -> Parquet con un archivo mini en el mismo formato de Kaggle."""
import importlib

import duckdb

CSV = """Timestamp,From Bank,Account,To Bank,Account,Amount Received,Receiving Currency,Amount Paid,Payment Currency,Payment Format,Is Laundering
2022/09/01 00:20,010,8000EBD30,010,8000EBD30,3697.34,US Dollar,3697.34,US Dollar,Reinvestment,0
2022/09/01 00:20,03208,8000F4580,001,8000F5340,0.01,US Dollar,0.01,US Dollar,Cheque,0
2022/09/01 00:00,03209,8000F4670,03209,8000F4670,14675.57,US Dollar,14675.57,US Dollar,Reinvestment,0
2022/09/01 00:06,021174,800737690,012,80011F990,2848.96,Euro,2848.96,Euro,ACH,1
"""

PATTERNS = """BEGIN LAUNDERING ATTEMPT - FAN-OUT:  Max 2-degree Fan-Out
2022/09/01 00:06,021174,800737690,012,80011F990,2848.96,Euro,2848.96,Euro,ACH,1
2022/09/01 04:32,021174,800737690,020,80020C5B0,8630.40,Euro,8630.40,Euro,ACH,1
END LAUNDERING ATTEMPT - FAN-OUT

BEGIN LAUNDERING ATTEMPT - CYCLE:  Max 3 hops
2022/09/02 10:00,001,A,002,B,100.00,US Dollar,100.00,US Dollar,ACH,1
2022/09/02 11:00,002,B,003,C,99.00,US Dollar,99.00,US Dollar,ACH,1
2022/09/02 12:00,003,C,001,A,98.00,US Dollar,98.00,US Dollar,ACH,1
END LAUNDERING ATTEMPT - CYCLE
"""


def _setup(tmp_path, monkeypatch):
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw" / "TEST_Trans.csv").write_text(CSV)
    (tmp_path / "raw" / "TEST_Patterns.txt").write_text(PATTERNS)
    monkeypatch.setenv("AML_DATA_DIR", str(tmp_path))
    import src.config
    import src.data.load
    importlib.reload(src.config)
    return importlib.reload(src.data.load)


def test_transactions(tmp_path, monkeypatch):
    load = _setup(tmp_path, monkeypatch)
    load.build_transactions("TEST")
    df = duckdb.sql(f"SELECT * FROM '{tmp_path}/processed/TEST_trans.parquet'").df()
    assert len(df) == 4
    assert df["ts"].notna().all()
    assert df.loc[0, "src"] == "010_8000EBD30"
    assert df.loc[1, "dst"] == "001_8000F5340"   # la segunda columna "Account" es el destino
    assert df["is_laundering"].sum() == 1


def test_patterns(tmp_path, monkeypatch):
    load = _setup(tmp_path, monkeypatch)
    df = load.parse_patterns("TEST")
    assert df["attempt_id"].nunique() == 2
    assert set(df["pattern"]) == {"FAN-OUT", "CYCLE"}
    assert (df["pattern"] == "CYCLE").sum() == 3
