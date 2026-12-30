"""
downtime_analysis.py
Reliability KPIs: Availability, MTTR, MTBF, SLA compliance.
Handles overlapping incidents and zero-failure edge cases.
"""
import pandas as pd
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import RAW_INCIDENTS, CLEAN_METRICS, DEFAULT_SLA, SLA_TARGETS, N_DAYS


def load_incidents(path=RAW_INCIDENTS) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["incident_start"] = pd.to_datetime(df["incident_start"], errors="coerce")
    df["incident_end"]   = pd.to_datetime(df["incident_end"],   errors="coerce")
    return df.dropna(subset=["incident_start", "incident_end"])


def merge_overlapping(intervals: list[tuple]) -> list[tuple]:
    """Merge overlapping (start, end) tuples to avoid double-counting."""
    if not intervals:
        return []
    intervals = sorted(intervals)
    merged = [intervals[0]]
    for start, end in intervals[1:]:
        if start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def total_downtime_minutes(incidents: pd.DataFrame,
                           server_id: str | None = None) -> float:
    df = incidents if server_id is None else incidents[
        incidents["server_id"] == server_id]
    intervals = list(zip(df["incident_start"], df["incident_end"]))
    merged = merge_overlapping(intervals)
    total = sum((e - s).total_seconds() / 60 for s, e in merged)
    return round(total, 2)


def availability(total_minutes: float, downtime_minutes: float) -> float:
    if total_minutes <= 0:
        return 100.0
    return round((total_minutes - downtime_minutes) / total_minutes * 100, 4)


def mttr(incidents: pd.DataFrame) -> float:
    """Mean Time To Recovery in minutes (resolved incidents only)."""
    resolved = incidents[incidents["incident_end"].notna()].copy()
    if resolved.empty:
        return 0.0
    resolved["duration"] = (
        resolved["incident_end"] - resolved["incident_start"]
    ).dt.total_seconds() / 60
    return round(resolved["duration"].mean(), 2)


def mtbf(incidents: pd.DataFrame, observation_minutes: float) -> float:
    """Mean Time Between Failures in minutes."""
    n = len(incidents)
    if n == 0:
        return float("inf")
    return round(observation_minutes / n, 2)


def sla_compliance(avail_pct: float, target_pct: float = DEFAULT_SLA) -> dict:
    compliant = avail_pct >= target_pct
    allowed_downtime = (1 - target_pct / 100) * N_DAYS * 24 * 60
    return {
        "availability_pct": avail_pct,
        "sla_target_pct":   target_pct,
        "compliant":        compliant,
        "allowed_downtime_min": round(allowed_downtime, 2),
    }


def server_reliability_summary(incidents: pd.DataFrame) -> pd.DataFrame:
    obs_min = N_DAYS * 24 * 60
    rows = []
    for srv_id, grp in incidents.groupby("server_id"):
        dt = total_downtime_minutes(grp)
        avail = availability(obs_min, dt)
        rows.append({
            "server_id":         srv_id,
            "incident_count":    len(grp),
            "total_downtime_min": dt,
            "availability_pct":  avail,
            "mttr_min":          mttr(grp),
            "mtbf_min":          mtbf(grp, obs_min),
            "sla_compliant":     avail >= DEFAULT_SLA,
        })
    return pd.DataFrame(rows).sort_values("availability_pct")


def service_reliability_summary(incidents: pd.DataFrame) -> pd.DataFrame:
    obs_min = N_DAYS * 24 * 60
    rows = []
    for svc, grp in incidents.groupby("service_name"):
        dt = total_downtime_minutes(grp)
        avail = availability(obs_min, dt)
        rows.append({
            "service_name":      svc,
            "incident_count":    len(grp),
            "total_downtime_min": dt,
            "availability_pct":  avail,
            "mttr_min":          mttr(grp),
            "mtbf_min":          mtbf(grp, obs_min),
            "sla_compliant":     avail >= DEFAULT_SLA,
        })
    return pd.DataFrame(rows).sort_values("availability_pct")


if __name__ == "__main__":
    inc = load_incidents()
    print("Server reliability:")
    print(server_reliability_summary(inc).to_string())
