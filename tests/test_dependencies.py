"""tests/test_dependencies.py"""
import pytest
import pandas as pd
import networkx as nx
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def _sample_deps():
    return pd.DataFrame({
        "service":         ["A","A","B","C"],
        "depends_on":      ["B","C","D","D"],
        "dependency_type": ["mandatory","optional","mandatory","mandatory"],
    })


def _build():
    from src.dependency_analysis import build_graph
    return build_graph(_sample_deps())


def test_graph_nodes():
    G = _build()
    assert set(G.nodes()) == {"A","B","C","D"}


def test_direct_dependencies():
    from src.dependency_analysis import direct_dependencies
    G = _build()
    assert set(direct_dependencies(G, "A")) == {"B","C"}


def test_dependent_services():
    from src.dependency_analysis import dependent_services
    G = _build()
    assert "A" in dependent_services(G, "B")


def test_blast_radius_direction():
    from src.dependency_analysis import blast_radius
    G = _build()
    # If D fails, A, B, C are all potentially affected
    br = blast_radius(G, "D")
    assert "A" in br["total_affected"]
    assert "B" in br["total_affected"]


def test_no_cycle_in_sample():
    from src.dependency_analysis import detect_cycles
    G = _build()
    cycles = detect_cycles(G)
    assert cycles == []


def test_cycle_detection():
    from src.dependency_analysis import detect_cycles, build_graph
    cyclic = pd.DataFrame({
        "service":    ["X","Y"],
        "depends_on": ["Y","X"],
        "dependency_type": ["mandatory","mandatory"],
    })
    G = build_graph(cyclic)
    cycles = detect_cycles(G)
    assert len(cycles) > 0


def test_criticality_ranking():
    from src.dependency_analysis import service_criticality
    G = _build()
    df = service_criticality(G)
    assert "criticality_score" in df.columns
    assert len(df) == 4
    # D has in-degree 2 (B and C both depend on it) - verify it scores higher than A
    d_score = df[df["service"] == "D"]["criticality_score"].values[0]
    a_score = df[df["service"] == "A"]["criticality_score"].values[0]
    assert d_score >= a_score
