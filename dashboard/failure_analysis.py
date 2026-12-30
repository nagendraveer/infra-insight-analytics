"""
dashboard/failure_analysis.py – Failure & Downtime Analysis page.
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.downtime_analysis import (service_reliability_summary,
                                    server_reliability_summary, mttr)
from src.visualizations import (bar_chart, donut_chart, heatmap,
                                  line_chart, ACCENT, RED, ORANGE)
from config import DEFAULT_SLA


def render(metrics: pd.DataFrame, incidents: pd.DataFrame):
    st.markdown("## Failure & Downtime Analysis")

    inc = incidents.copy()
    inc["incident_start"] = pd.to_datetime(inc["incident_start"], errors="coerce")
    inc["date"] = inc["incident_start"].dt.date
    inc["hour"] = inc["incident_start"].dt.hour
    inc["dow"]  = inc["incident_start"].dt.dayofweek

    # ── KPIs ──────────────────────────────────────────────────────────────
    svc_rel = service_reliability_summary(incidents)
    srv_rel = server_reliability_summary(incidents)
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Total Incidents",   f"{len(inc):,}")
    c2.metric("Critical Incidents",f"{(inc['severity']=='Critical').sum():,}")
    c3.metric("Avg MTTR",          f"{mttr(incidents):.1f} min")
    c4.metric("SLA Violations",
              f"{(svc_rel['availability_pct'] < DEFAULT_SLA).sum()} services")

    st.divider()

    # ── Incident timeline ─────────────────────────────────────────────────
    daily_inc = inc.groupby("date").size().reset_index(name="count")
    fig1 = bar_chart(daily_inc, "date", "count", "Daily Incident Timeline")
    st.plotly_chart(fig1, use_container_width=True)

    col_a, col_b = st.columns(2)
    with col_a:
        cat_counts = inc["incident_category"].value_counts().reset_index()
        cat_counts.columns = ["category","count"]
        fig2 = bar_chart(cat_counts, "count", "category",
                         "Incident Categories", orientation="h")
        st.plotly_chart(fig2, use_container_width=True)

    with col_b:
        sev_counts = inc["severity"].value_counts()
        fig3 = donut_chart(sev_counts.index.tolist(),
                           sev_counts.values.tolist(),
                           "Severity Distribution")
        st.plotly_chart(fig3, use_container_width=True)

    # ── Service downtime ──────────────────────────────────────────────────
    col_c, col_d = st.columns(2)
    with col_c:
        fig4 = bar_chart(
            svc_rel.head(10), "total_downtime_min", "service_name",
            "Service Downtime (min)", orientation="h")
        st.plotly_chart(fig4, use_container_width=True)

    with col_d:
        fig5 = bar_chart(
            svc_rel.head(10), "mttr_min", "service_name",
            "MTTR by Service (min)", orientation="h")
        st.plotly_chart(fig5, use_container_width=True)

    # ── Failure heatmap: hour × day-of-week ───────────────────────────────
    pivot = inc.groupby(["dow","hour"]).size().unstack(fill_value=0)
    if not pivot.empty:
        pivot.index = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][:len(pivot)]
        fig6 = heatmap(pivot, "Failure Frequency Heatmap (Day × Hour)")
        st.plotly_chart(fig6, use_container_width=True)

    # ── SLA violations table ──────────────────────────────────────────────
    st.markdown("### SLA Compliance")
    sla_df = svc_rel[["service_name","availability_pct","sla_compliant",
                       "incident_count","total_downtime_min","mttr_min"]]
    st.dataframe(sla_df.round(3), use_container_width=True, hide_index=True)

    # ── Incident details ──────────────────────────────────────────────────
    st.markdown("### Incident Details")
    show_cols = ["incident_id","server_id","service_name","severity",
                 "incident_category","duration_minutes","affected_users",
                 "simulated_root_cause","recovery_action"]
    show = [c for c in show_cols if c in inc.columns]
    st.dataframe(inc[show].sort_values("duration_minutes", ascending=False).head(100),
                 use_container_width=True, hide_index=True)
