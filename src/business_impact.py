"""
business_impact.py
Financial impact analysis in INR.
All results are estimates derived from synthetic data and configurable assumptions.
"""
import pandas as pd
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (RAW_INCIDENTS, CLEAN_METRICS, BUSINESS_IMPACT, PROC_DIR,
                    DEFAULT_REVENUE_PER_MIN_INR, CURRENCY,
                    UNDERUTIL_CPU, UNDERUTIL_MEM, UNDERUTIL_DAYS, N_DAYS)

PROC_DIR.mkdir(parents=True, exist_ok=True)

# Revenue weight per service (fraction of total revenue at risk)
SERVICE_REVENUE_WEIGHT = {
    "Payment Service":           0.30,
    "Order Management Service":  0.20,
    "API Gateway":               0.15,
    "Frontend Application":      0.10,
    "Authentication Service":    0.08,
    "MySQL Database":            0.07,
    "Inventory Service":         0.04,
    "User Management Service":   0.03,
    "Redis Cache":               0.01,
    "Backend Application":       0.01,
    "Load Balancer":             0.005,
    "Notification Service":      0.005,
    "Logging Service":           0.0,
}
DEFAULT_WEIGHT = 0.01


def revenue_loss(downtime_min: float, service: str,
                 rev_per_min: float = DEFAULT_REVENUE_PER_MIN_INR) -> float:
    weight = SERVICE_REVENUE_WEIGHT.get(service, DEFAULT_WEIGHT)
    return round(downtime_min * rev_per_min * weight, 2)


def compute_service_impact(incidents: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for svc, grp in incidents.groupby("service_name"):
        total_dt = grp["duration_minutes"].sum()
        loss     = revenue_loss(total_dt, svc)
        rows.append({
            "service_name":       svc,
            "incident_count":     len(grp),
            "total_downtime_min": round(total_dt, 2),
            "estimated_loss_inr": loss,
            "avg_affected_users": round(grp["affected_users"].mean(), 0) if "affected_users" in grp.columns else 0,
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.sort_values("estimated_loss_inr", ascending=False)


def compute_monthly_impact(incidents: pd.DataFrame) -> pd.DataFrame:
    inc = incidents.copy()
    inc["month"] = pd.to_datetime(inc["incident_start"], errors="coerce").dt.to_period("M")
    rows = []
    for (month, svc), grp in inc.groupby(["month", "service_name"]):
        total_dt = grp["duration_minutes"].sum()
        loss     = revenue_loss(total_dt, svc)
        rows.append({
            "month":              str(month),
            "service_name":       svc,
            "total_downtime_min": round(total_dt, 2),
            "estimated_loss_inr": loss,
        })
    return pd.DataFrame(rows)


def compute_severity_impact(incidents: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for sev, grp in incidents.groupby("severity"):
        total_dt = grp["duration_minutes"].sum()
        loss = sum(revenue_loss(row["duration_minutes"], row["service_name"])
                   for _, row in grp.iterrows())
        rows.append({
            "severity":           sev,
            "incident_count":     len(grp),
            "total_downtime_min": round(total_dt, 2),
            "estimated_loss_inr": round(loss, 2),
        })
    return pd.DataFrame(rows).sort_values("estimated_loss_inr", ascending=False)


def underutilised_servers(metrics: pd.DataFrame) -> pd.DataFrame:
    """Servers with avg CPU < threshold and avg MEM < threshold over sufficient days."""
    metrics["timestamp"] = pd.to_datetime(metrics["timestamp"], errors="coerce")
    grp = metrics.groupby("server_id").agg(
        server_name  =("server_name",  "first"),
        service_name =("service_name", "first"),
        environment  =("environment",  "first"),
        avg_cpu      =("cpu_usage_percent",   "mean"),
        avg_mem      =("memory_usage_percent", "mean"),
        obs_days     =("timestamp", lambda s: (s.max() - s.min()).days),
        hourly_cost  =("hourly_infrastructure_cost_inr", "first"),
    ).reset_index()
    mask = (
        (grp["avg_cpu"] < UNDERUTIL_CPU) &
        (grp["avg_mem"] < UNDERUTIL_MEM) &
        (grp["obs_days"] >= UNDERUTIL_DAYS)
    )
    under = grp[mask].copy()
    under["monthly_cost_inr"]    = under["hourly_cost"] * 24 * 30
    under["potential_saving_inr"] = (under["monthly_cost_inr"] * 0.40).round(2)
    return under.sort_values("potential_saving_inr", ascending=False)


def run_business_impact() -> pd.DataFrame:
    incidents = pd.read_csv(RAW_INCIDENTS)
    metrics   = pd.read_csv(CLEAN_METRICS, low_memory=False)

    svc_impact = compute_service_impact(incidents)
    svc_impact.to_csv(BUSINESS_IMPACT, index=False)
    print(f"Business impact computed for {len(svc_impact)} services.")
    return svc_impact


if __name__ == "__main__":
    run_business_impact()
