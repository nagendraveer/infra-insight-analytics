"""
dashboard/dependency_dashboard.py – Service Dependency Analytics page.
"""
import streamlit as st
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.dependency_analysis import (load_graph, blast_radius,
                                      single_points_of_failure,
                                      service_criticality,
                                      direct_dependencies,
                                      dependent_services,
                                      all_upstream_dependents,
                                      detect_cycles, dependency_depth)
from src.visualizations import dependency_graph
from config import RAW_DEPS


def render(incidents: pd.DataFrame | None = None):
    st.markdown("## Service Dependency Analytics")

    G = load_graph(RAW_DEPS)
    services = sorted(G.nodes())

    # ── Service selector ──────────────────────────────────────────────────
    sel = st.selectbox("Select a Service to Analyse", services)

    # Build node status from incidents
    node_status = {}
    if incidents is not None and not incidents.empty:
        inc_counts = incidents.groupby("service_name").size()
        for svc in services:
            cnt = inc_counts.get(svc, 0)
            if cnt > 20:
                node_status[svc] = "critical"
            elif cnt > 10:
                node_status[svc] = "warning"
            else:
                node_status[svc] = "healthy"
    node_status[sel] = "selected"

    # ── Dependency graph ──────────────────────────────────────────────────
    fig = dependency_graph(G, node_status)
    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # ── Analysis for selected service ─────────────────────────────────────
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(f"### {sel}")
        direct_deps  = direct_dependencies(G, sel)
        dep_services = dependent_services(G, sel)
        affected     = all_upstream_dependents(G, sel)
        br           = blast_radius(G, sel)
        depth        = dependency_depth(G, sel)

        st.markdown(f"**Direct Dependencies:** {', '.join(direct_deps) or 'None'}")
        st.markdown(f"**Services Depending on This:** {', '.join(dep_services) or 'None'}")
        st.markdown(f"**All Potentially Affected:** {', '.join(affected) or 'None'}")
        st.markdown(f"**Blast Radius:** {br['blast_radius_count']} services "
                    f"({br['blast_radius_pct']}%)")
        st.markdown(f"**Dependency Depth:** {depth}")

    with col_b:
        # Criticality ranking
        crit_df = service_criticality(G)
        sel_row = crit_df[crit_df["service"] == sel]
        if not sel_row.empty:
            score = sel_row.iloc[0]["criticality_score"]
            st.metric("Criticality Score", f"{score:.2f}")
        st.markdown("### Service Criticality Ranking")
        st.dataframe(crit_df[["service","criticality_score",
                               "blast_radius_count","in_degree","betweenness"]].head(10),
                     use_container_width=True, hide_index=True)

    # ── Single points of failure ──────────────────────────────────────────
    st.markdown("### Potential Single Points of Failure")
    spofs = single_points_of_failure(G)
    if spofs:
        st.dataframe(pd.DataFrame(spofs), use_container_width=True, hide_index=True)
    else:
        st.success("No single points of failure detected in the dependency graph.")

    # ── Cycle detection ───────────────────────────────────────────────────
    cycles = detect_cycles(G)
    if cycles:
        st.warning(f"Dependency cycles detected: {cycles}")
    else:
        st.success("No circular dependencies detected.")

    # ── Legend ────────────────────────────────────────────────────────────
    st.markdown("""
    **Node Colours:**
    🟢 Healthy &nbsp;|&nbsp; 🟡 Warning &nbsp;|&nbsp; 🔴 Critical &nbsp;|&nbsp;
    🔵 Selected &nbsp;|&nbsp; ⚫ Default
    """)
