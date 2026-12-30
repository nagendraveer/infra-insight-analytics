"""
dashboard/business_dashboard.py – Business Impact Analytics page.
"""
import streamlit as st
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.business_impact import (compute_service_impact, compute_monthly_impact,
                                   compute_severity_impact, underutilised_servers)
from src.visualizations import bar_chart, line_chart, donut_chart


def render(metrics: pd.DataFrame, incidents: pd.DataFrame):
    st.markdown("## Business Impact Analytics")
    st.caption("All financial figures are estimates derived from synthetic data "
               "and configurable assumptions (INR).")

    svc_impact  = compute_service_impact(incidents)
    sev_impact  = compute_severity_impact(incidents)
    monthly     = compute_monthly_impact(incidents)
    under       = underutilised_servers(metrics)

    total_loss  = svc_impact["estimated_loss_inr"].sum()
    total_dt    = svc_impact["total_downtime_min"].sum()
    total_inc   = svc_impact["incident_count"].sum()
    total_saving= under["potential_saving_inr"].sum() if not under.empty else 0

    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Total Est. Loss (INR)",    f"₹{total_loss:,.0f}")
    c2.metric("Total Downtime (min)",     f"{total_dt:,.0f}")
    c3.metric("Total Incidents",          f"{total_inc:,}")
    c4.metric("Potential Monthly Saving", f"₹{total_saving:,.0f}")

    st.divider()

    col_a, col_b = st.columns(2)
    with col_a:
        fig1 = bar_chart(svc_impact.head(10), "estimated_loss_inr", "service_name",
                         "Estimated Loss by Service (INR)", orientation="h")
        st.plotly_chart(fig1, use_container_width=True)

    with col_b:
        fig2 = donut_chart(
            sev_impact["severity"].tolist(),
            sev_impact["estimated_loss_inr"].tolist(),
            "Loss by Incident Severity")
        st.plotly_chart(fig2, use_container_width=True)

    # ── Monthly trend ─────────────────────────────────────────────────────
    monthly_total = (monthly.groupby("month")["estimated_loss_inr"]
                     .sum().reset_index())
    fig3 = line_chart(monthly_total, "month", "estimated_loss_inr",
                      "Monthly Estimated Loss (INR)")
    st.plotly_chart(fig3, use_container_width=True)

    # ── Underutilised servers ─────────────────────────────────────────────
    st.markdown("### Underutilised Servers – Cost Optimisation")
    if under.empty:
        st.info("No underutilised servers found.")
    else:
        st.dataframe(under[["server_name","service_name","avg_cpu","avg_mem",
                             "hourly_cost","monthly_cost_inr","potential_saving_inr"]].round(2),
                     use_container_width=True, hide_index=True)

    # ── Service impact table ──────────────────────────────────────────────
    st.markdown("### Service Financial Impact")
    st.dataframe(svc_impact.round(2), use_container_width=True, hide_index=True)

    st.markdown("""
    **Assumptions:**
    - Revenue per minute: ₹5,000 (configurable in config.py)
    - Service revenue weights reflect relative business criticality
    - Potential saving = 40% of monthly cost for underutilised servers
    - All figures are estimates for educational purposes only
    """)
