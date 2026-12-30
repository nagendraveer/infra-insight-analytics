"""
dashboard/simulator.py – What-If Failure Simulator page.
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.dependency_analysis import load_graph, blast_radius
from src.visualizations import DARK_BG, CARD_BG, TEXT_COLOR, ACCENT, RED, GREEN, ORANGE
from config import RAW_DEPS, DEFAULT_REVENUE_PER_MIN_INR
from src.business_impact import SERVICE_REVENUE_WEIGHT


def _sim_loss(downtime_min, rev_per_min, traffic_pct, service):
    weight = SERVICE_REVENUE_WEIGHT.get(service, 0.01)
    return round(downtime_min * rev_per_min * (traffic_pct / 100) * weight, 2)


def render():
    st.markdown("## What-If Failure Simulator")
    st.caption("Simulated scenarios only. Results are estimates, not predictions.")

    G = load_graph(RAW_DEPS)
    services = sorted(G.nodes())

    # ── Controls ──────────────────────────────────────────────────────────
    col_a, col_b = st.columns(2)
    with col_a:
        failed_svc   = st.selectbox("Failed Service", services)
        duration_min = st.slider("Failure Duration (minutes)", 5, 1440, 60)
        affected_users = st.number_input("Affected Users", 100, 1_000_000, 10_000, step=1000)
        traffic_pct  = st.slider("Traffic Affected (%)", 1, 100, 100)

    with col_b:
        rev_per_min  = st.number_input("Revenue per Minute (INR)",
                                        100, 1_000_000, DEFAULT_REVENUE_PER_MIN_INR,
                                        step=500)
        recovery_imp = st.slider("Recovery Time Improvement (%)", 0, 90, 30)
        maint_cost   = st.number_input("Preventive Maintenance Cost (INR)",
                                        0, 10_000_000, 50_000, step=5000)
        prevent_eff  = st.slider("Prevention Effectiveness (%)", 0, 100, 70)

    st.divider()

    # ── Calculations ──────────────────────────────────────────────────────
    br = blast_radius(G, failed_svc)
    directly_affected   = br["directly_affected"]
    total_affected_svcs = br["total_affected"]
    blast_count         = br["blast_radius_count"]

    base_loss    = _sim_loss(duration_min, rev_per_min, traffic_pct, failed_svc)
    improved_dur = duration_min * (1 - recovery_imp / 100)
    improved_loss= _sim_loss(improved_dur, rev_per_min, traffic_pct, failed_svc)
    avoided_loss = base_loss - improved_loss
    prevented_loss = base_loss * (prevent_eff / 100)
    net_savings  = prevented_loss - maint_cost
    roi          = (net_savings / maint_cost * 100) if maint_cost > 0 else float("inf")

    # ── Results ───────────────────────────────────────────────────────────
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Blast Radius",        f"{blast_count} services")
    c2.metric("Est. Revenue Loss",   f"₹{base_loss:,.0f}")
    c3.metric("Loss After Improvement", f"₹{improved_loss:,.0f}")
    c4.metric("Net Savings (Prevention)", f"₹{net_savings:,.0f}")

    c5,c6,c7,c8 = st.columns(4)
    c5.metric("Avoided Loss",        f"₹{avoided_loss:,.0f}")
    c6.metric("Prevented Loss",      f"₹{prevented_loss:,.0f}")
    c7.metric("ROI",                 f"{roi:.1f}%" if maint_cost > 0 else "∞")
    c8.metric("Affected Users",      f"{int(affected_users * traffic_pct/100):,}")

    st.markdown(f"**Directly Affected:** {', '.join(directly_affected) or 'None'}")
    st.markdown(f"**All Potentially Affected:** {', '.join(total_affected_svcs) or 'None'}")

    # ── Comparison chart ──────────────────────────────────────────────────
    fig = go.Figure(go.Bar(
        x=["Current Loss","Improved Loss","Maintenance Cost","Net Savings"],
        y=[base_loss, improved_loss, maint_cost, max(net_savings, 0)],
        marker_color=[RED, ORANGE, ACCENT, GREEN],
        text=[f"₹{v:,.0f}" for v in [base_loss, improved_loss,
                                       maint_cost, max(net_savings, 0)]],
        textposition="outside",
    ))
    fig.update_layout(
        paper_bgcolor=DARK_BG, plot_bgcolor=CARD_BG,
        font=dict(color=TEXT_COLOR),
        title="Financial Impact Comparison (INR)",
        yaxis_title="INR",
    )
    st.plotly_chart(fig, use_container_width=True)

    # ── Dynamic recommendations ───────────────────────────────────────────
    st.markdown("### Recommendations")
    if net_savings > 0:
        st.success(f"Preventive maintenance is financially justified. "
                   f"ROI: {roi:.1f}%. Invest ₹{maint_cost:,} to save ₹{prevented_loss:,.0f}.")
    else:
        st.warning("Preventive maintenance cost exceeds estimated savings at current parameters. "
                   "Consider reducing maintenance cost or increasing prevention effectiveness.")

    if blast_count >= 5:
        st.error(f"{failed_svc} has a high blast radius ({blast_count} services). "
                 "Implement circuit breakers and redundancy immediately.")
    elif blast_count >= 2:
        st.warning(f"{failed_svc} affects {blast_count} downstream services. "
                   "Review failover mechanisms.")

    st.markdown("""
    **Formulas used:**
    - Est. Revenue Loss = Duration × Rev/min × Traffic% × Service Weight
    - Avoided Loss = Baseline Loss − Improved Loss
    - Prevented Loss = Baseline Loss × Prevention Effectiveness%
    - Net Savings = Prevented Loss − Maintenance Cost
    - ROI = Net Savings / Maintenance Cost × 100
    """)
