"""
dashboard/overview.py – Executive Overview page.
"""
import streamlit as st
import pandas as pd
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.downtime_analysis import (load_incidents, server_reliability_summary,
                                    service_reliability_summary, mttr, mtbf,
                                    total_downtime_minutes, availability)
from src.business_impact import compute_service_impact
from src.visualizations import (line_chart, bar_chart, donut_chart,
                                  gauge, DARK_BG, CARD_BG, TEXT_COLOR,
                                  ACCENT, RED, ORANGE, GREEN)
from config import N_DAYS, DEFAULT_SLA
import plotly.express as px


def _kpi(col, label, value, delta=None, help_text=None):
    col.metric(label, value, delta=delta, help=help_text)


def render(metrics: pd.DataFrame, incidents: pd.DataFrame,
           anomaly_df: pd.DataFrame | None, health_df: pd.DataFrame | None):
    st.markdown("## Executive Overview")
    st.caption("Synthetic Historical Dataset · 90-day observation window")

    obs_min = N_DAYS * 24 * 60
    total_dt = total_downtime_minutes(incidents)
    avail    = availability(obs_min, total_dt)
    n_servers = metrics["server_id"].nunique()
    n_inc     = len(incidents)
    n_crit    = (incidents["severity"] == "Critical").sum()
    avg_mttr  = mttr(incidents)
    avg_mtbf  = mtbf(incidents, obs_min)
    n_anom    = int(anomaly_df["ensemble_anomaly"].sum()) if anomaly_df is not None else 0
    svc_impact = compute_service_impact(incidents)
    total_loss = svc_impact["estimated_loss_inr"].sum()
    avg_health = health_df["health_score"].mean() if health_df is not None else 0
    sla_ok     = avail >= DEFAULT_SLA

    # ── KPI row ────────────────────────────────────────────────────────────
    c1,c2,c3,c4,c5 = st.columns(5)
    _kpi(c1, "Total Servers",    n_servers)
    _kpi(c2, "Total Incidents",  f"{n_inc:,}")
    _kpi(c3, "Availability",     f"{avail:.3f}%",
         delta="SLA Met" if sla_ok else "SLA Breach",
         help_text=f"SLA target: {DEFAULT_SLA}%")
    _kpi(c4, "Total Downtime",   f"{total_dt:,.0f} min")
    _kpi(c5, "Critical Incidents", f"{n_crit:,}")

    c6,c7,c8,c9,c10 = st.columns(5)
    _kpi(c6, "MTTR",             f"{avg_mttr:.1f} min")
    _kpi(c7, "MTBF",             f"{avg_mtbf:.0f} min")
    _kpi(c8, "Anomalies Detected", f"{n_anom:,}")
    _kpi(c9, "Est. Financial Loss", f"₹{total_loss:,.0f}")
    _kpi(c10,"Avg Health Score",  f"{avg_health:.1f}/100")

    st.divider()

    # ── Charts row 1 ───────────────────────────────────────────────────────
    col_a, col_b = st.columns(2)
    with col_a:
        daily = metrics.copy()
        daily["date"] = pd.to_datetime(daily["timestamp"], errors="coerce").dt.date
        trend = daily.groupby("date")[["cpu_usage_percent","memory_usage_percent"]].mean().reset_index()
        fig = line_chart(trend, "date",
                         ["cpu_usage_percent","memory_usage_percent"],
                         "Daily CPU & Memory Trend (%)")
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        inc2 = incidents.copy()
        inc2["date"] = pd.to_datetime(inc2["incident_start"], errors="coerce").dt.date
        inc_trend = inc2.groupby("date").size().reset_index(name="incidents")
        fig2 = bar_chart(inc_trend, "date", "incidents", "Daily Incident Count")
        st.plotly_chart(fig2, use_container_width=True)

    # ── Charts row 2 ───────────────────────────────────────────────────────
    col_c, col_d = st.columns(2)
    with col_c:
        svc_dt = service_reliability_summary(incidents)[
            ["service_name","total_downtime_min"]].head(10)
        fig3 = bar_chart(svc_dt, "total_downtime_min", "service_name",
                         "Top Services by Downtime (min)", orientation="h")
        st.plotly_chart(fig3, use_container_width=True)

    with col_d:
        sev_counts = incidents["severity"].value_counts()
        fig4 = donut_chart(sev_counts.index.tolist(),
                           sev_counts.values.tolist(),
                           "Incident Severity Distribution")
        st.plotly_chart(fig4, use_container_width=True)

    # ── Health gauge + top critical servers ───────────────────────────────
    col_e, col_f = st.columns([1, 2])
    with col_e:
        fig5 = gauge(round(avg_health, 1), "Avg Infrastructure Health")
        st.plotly_chart(fig5, use_container_width=True)

    with col_f:
        if health_df is not None:
            st.markdown("**Top 5 Critical Servers**")
            top5 = health_df.nsmallest(5, "health_score")[
                ["server_name","service_name","health_score","health_category","top_risk_factor"]]
            st.dataframe(top5, use_container_width=True, hide_index=True)
