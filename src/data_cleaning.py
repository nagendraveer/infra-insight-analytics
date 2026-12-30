"""
data_cleaning.py
Full data cleaning and feature engineering pipeline.
Distinguishes genuine infrastructure anomalies from data quality issues.
"""
import pandas as pd
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (RAW_METRICS, CLEAN_METRICS, PROC_DIR,
                    REPORT_DIR, RANDOM_SEED)

PROC_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

PCT_COLS = ["cpu_usage_percent", "memory_usage_percent",
            "disk_usage_percent", "packet_loss_percent", "error_rate_percent"]
NUM_COLS = ["cpu_usage_percent", "memory_usage_percent", "disk_usage_percent",
            "network_latency_ms", "network_in_mbps", "network_out_mbps",
            "packet_loss_percent", "response_time_ms", "request_count",
            "error_count", "error_rate_percent", "active_connections",
            "disk_io_mbps", "downtime_minutes"]
CAT_COLS = ["environment", "server_status", "incident_status",
            "criticality_level", "operating_system"]
VALID_ENVS    = {"Production", "Development", "Testing", "Staging"}
VALID_STATUS  = {"UP", "DOWN", "MAINTENANCE"}
VALID_INC     = {"OPEN", "RESOLVED", "NONE"}
VALID_CRIT    = {"Critical", "High", "Medium", "Low"}


def load_raw(path: Path = RAW_METRICS) -> pd.DataFrame:
    return pd.read_csv(path, low_memory=False)


def fix_timestamps(df: pd.DataFrame) -> pd.DataFrame:
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    return df


def remove_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    before = len(df)
    df = df.drop_duplicates(
        subset=["timestamp", "server_id"], keep="first")
    return df, before - len(df)


def fix_invalid_percentages(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Cap percentages at [0, 100]. Values >100 are data errors, not anomalies."""
    count = 0
    for col in PCT_COLS:
        if col not in df.columns:
            continue
        mask = df[col].notna() & ((df[col] < 0) | (df[col] > 100))
        count += mask.sum()
        df.loc[mask, col] = df.loc[mask, col].clip(0, 100)
    return df, count


def standardise_categoricals(df: pd.DataFrame) -> pd.DataFrame:
    df["environment"] = df["environment"].str.strip().str.title()
    df["server_status"] = df["server_status"].str.strip().str.upper()
    df["incident_status"] = df["incident_status"].str.strip().str.upper()
    df["criticality_level"] = df["criticality_level"].str.strip().str.title()
    # Replace unknown values with NaN then fill
    df.loc[~df["environment"].isin(VALID_ENVS), "environment"] = np.nan
    df.loc[~df["server_status"].isin(VALID_STATUS), "server_status"] = "UP"
    df.loc[~df["incident_status"].isin(VALID_INC), "incident_status"] = "NONE"
    df["environment"] = df.groupby("server_id")["environment"].transform(
        lambda s: s.fillna(s.mode()[0] if not s.mode().empty else "Production"))
    return df


def handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    # Fill numeric missing values per server using forward-fill then median
    df = df.sort_values(["server_id", "timestamp"])
    for col in NUM_COLS:
        if col not in df.columns:
            continue
        df[col] = df.groupby("server_id")[col].transform(
            lambda s: s.ffill().fillna(s.median()))
    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["server_id", "timestamp"]).reset_index(drop=True)
    ts = df["timestamp"]
    df["hour"]             = ts.dt.hour
    df["day"]              = ts.dt.day
    df["month"]            = ts.dt.month
    df["day_of_week"]      = ts.dt.dayofweek
    df["is_weekend"]       = (df["day_of_week"] >= 5).astype(int)
    df["is_business_hour"] = ((df["hour"] >= 9) & (df["hour"] <= 18)).astype(int)

    # Rolling features per server (window=10 observations, min_periods=1)
    grp = df.groupby("server_id", group_keys=False)
    df["cpu_rolling_avg"]     = grp["cpu_usage_percent"].transform(
        lambda s: s.rolling(10, min_periods=1).mean())
    df["memory_rolling_avg"]  = grp["memory_usage_percent"].transform(
        lambda s: s.rolling(10, min_periods=1).mean())
    df["latency_rolling_avg"] = grp["network_latency_ms"].transform(
        lambda s: s.rolling(10, min_periods=1).mean())
    df["rolling_error_rate"]  = grp["error_rate_percent"].transform(
        lambda s: s.rolling(10, min_periods=1).mean())

    # Composite scores
    df["resource_utilization_score"] = (
        df["cpu_usage_percent"] * 0.35 +
        df["memory_usage_percent"] * 0.35 +
        df["disk_usage_percent"] * 0.30
    ).round(2)

    # Simple server health score (inverted utilisation + penalty for errors)
    df["server_health_score"] = np.clip(
        100
        - df["cpu_usage_percent"]  * 0.25
        - df["memory_usage_percent"] * 0.25
        - df["disk_usage_percent"] * 0.15
        - df["error_rate_percent"] * 2.0
        - df["packet_loss_percent"] * 1.5,
        0, 100
    ).round(2)

    df["risk_level"] = pd.cut(
        df["server_health_score"],
        bins=[-1, 39, 59, 74, 89, 100],
        labels=["Critical", "High Risk", "Warning", "Healthy", "Excellent"]
    )
    return df


def clean(path: Path = RAW_METRICS) -> pd.DataFrame:
    raw = load_raw(path)
    report = {"raw_rows": len(raw), "raw_cols": len(raw.columns)}

    df = fix_timestamps(raw)
    report["invalid_timestamps"] = df["timestamp"].isna().sum()
    df = df.dropna(subset=["timestamp"])

    df, n_dup = remove_duplicates(df)
    report["duplicates_removed"] = n_dup

    df, n_bad_pct = fix_invalid_percentages(df)
    report["invalid_percentages_fixed"] = n_bad_pct

    df = standardise_categoricals(df)
    report["missing_before_fill"] = df[NUM_COLS].isna().sum().sum()
    df = handle_missing_values(df)
    report["missing_after_fill"] = df[NUM_COLS].isna().sum().sum()

    df = engineer_features(df)
    report["clean_rows"] = len(df)
    report["clean_cols"] = len(df.columns)

    df.to_csv(CLEAN_METRICS, index=False)
    _save_quality_report(report)
    print(f"Cleaning complete: {report['raw_rows']:,} -> {report['clean_rows']:,} rows")
    return df


def _save_quality_report(report: dict):
    lines = ["# Data Quality Report\n",
             "**Dataset:** infrastructure_metrics.csv  \n",
             "**Generated by:** InfraInsight data_cleaning.py\n\n",
             "| Metric | Value |\n", "|---|---|\n"]
    for k, v in report.items():
        lines.append(f"| {k.replace('_',' ').title()} | {v:,} |\n")
    (REPORT_DIR / "data_quality_report.md").write_text("".join(lines))


if __name__ == "__main__":
    clean()
