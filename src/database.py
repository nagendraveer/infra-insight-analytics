"""
database.py
Initialises SQLite (default) or MySQL database and loads cleaned data.
Idempotent: safe to run multiple times.
"""
import pandas as pd
import sqlalchemy as sa
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (DB_PATH, CLEAN_METRICS, RAW_INCIDENTS, RAW_SERVERS,
                    RAW_DEPS, PROC_DIR, ANOMALY_RESULTS, BUSINESS_IMPACT,
                    MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASS, MYSQL_DB)


def get_sqlite_engine() -> sa.Engine:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sa.create_engine(f"sqlite:///{DB_PATH}", echo=False)


def get_mysql_engine() -> sa.Engine:
    url = (f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASS}"
           f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}")
    return sa.create_engine(url, echo=False)


def get_engine(use_mysql: bool = False) -> sa.Engine:
    if use_mysql:
        try:
            eng = get_mysql_engine()
            with eng.connect():
                pass
            return eng
        except Exception as e:
            print(f"MySQL unavailable ({e}), falling back to SQLite.")
    return get_sqlite_engine()


def _load_csv(path: Path) -> pd.DataFrame | None:
    if path.exists():
        return pd.read_csv(path, low_memory=False)
    return None


def init_db(engine: sa.Engine):
    """Create tables and load data. Replaces existing tables on each run."""
    tables = {
        "servers":                RAW_SERVERS,
        "service_dependencies":   RAW_DEPS,
        "infrastructure_metrics": CLEAN_METRICS,
        "incidents":              RAW_INCIDENTS,
    }
    for tbl, path in tables.items():
        df = _load_csv(path)
        if df is not None:
            df.to_sql(tbl, engine, if_exists="replace", index=False,
                      chunksize=5000)
            print(f"  Loaded {tbl}: {len(df):,} rows")
        else:
            print(f"  Skipped {tbl}: file not found")

    # Optional processed tables
    for tbl, path in [("anomaly_results", ANOMALY_RESULTS),
                      ("business_impact",  BUSINESS_IMPACT)]:
        df = _load_csv(path)
        if df is not None:
            df.to_sql(tbl, engine, if_exists="replace", index=False)
            print(f"  Loaded {tbl}: {len(df):,} rows")


def run_query(sql: str, engine: sa.Engine) -> pd.DataFrame:
    with engine.connect() as conn:
        return pd.read_sql_query(sa.text(sql), conn)


if __name__ == "__main__":
    eng = get_engine()
    print("Initialising database …")
    init_db(eng)
    print("Database ready.")
