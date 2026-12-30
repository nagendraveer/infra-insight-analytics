"""
dependency_analysis.py
Service dependency graph analysis using NetworkX.
A -> B means A depends on B (B must be healthy for A to work).
"""
import pandas as pd
import networkx as nx
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import RAW_DEPS


def build_graph(deps: pd.DataFrame) -> nx.DiGraph:
    """Build directed dependency graph from dependency DataFrame."""
    G = nx.DiGraph()
    for _, row in deps.iterrows():
        G.add_edge(row["service"], row["depends_on"],
                   dependency_type=row.get("dependency_type", "mandatory"))
    return G


def load_graph(path=RAW_DEPS) -> nx.DiGraph:
    deps = pd.read_csv(path)
    return build_graph(deps)


def direct_dependencies(G: nx.DiGraph, service: str) -> list[str]:
    """Services that `service` directly depends on."""
    return list(G.successors(service))


def dependent_services(G: nx.DiGraph, service: str) -> list[str]:
    """Services that directly depend on `service`."""
    return list(G.predecessors(service))


def all_upstream_dependents(G: nx.DiGraph, service: str) -> list[str]:
    """All services that would be affected if `service` fails (reverse reachability)."""
    reverse = G.reverse(copy=True)
    try:
        reachable = nx.descendants(reverse, service)
    except nx.NetworkXError:
        reachable = set()
    return list(reachable - {service})


def blast_radius(G: nx.DiGraph, service: str) -> dict:
    """Calculate blast radius when `service` fails."""
    affected = all_upstream_dependents(G, service)
    total    = G.number_of_nodes()
    return {
        "failed_service":    service,
        "directly_affected": dependent_services(G, service),
        "total_affected":    affected,
        "blast_radius_count": len(affected),
        "blast_radius_pct":  round(len(affected) / max(total, 1) * 100, 2),
    }


def single_points_of_failure(G: nx.DiGraph) -> list[dict]:
    """Nodes whose removal disconnects the graph (articulation points on undirected)."""
    undirected = G.to_undirected()
    spofs = list(nx.articulation_points(undirected))
    result = []
    for s in spofs:
        br = blast_radius(G, s)
        result.append({
            "service":            s,
            "blast_radius_count": br["blast_radius_count"],
            "blast_radius_pct":   br["blast_radius_pct"],
        })
    return sorted(result, key=lambda x: x["blast_radius_count"], reverse=True)


def service_criticality(G: nx.DiGraph) -> pd.DataFrame:
    """Rank services by in-degree (how many depend on them) + betweenness centrality."""
    betweenness = nx.betweenness_centrality(G)
    rows = []
    for node in G.nodes():
        br = blast_radius(G, node)
        rows.append({
            "service":            node,
            "in_degree":          G.in_degree(node),
            "out_degree":         G.out_degree(node),
            "betweenness":        round(betweenness.get(node, 0), 4),
            "blast_radius_count": br["blast_radius_count"],
            "blast_radius_pct":   br["blast_radius_pct"],
        })
    df = pd.DataFrame(rows)
    df["criticality_score"] = (
        df["in_degree"] * 0.4 +
        df["betweenness"] * 100 * 0.3 +
        df["blast_radius_count"] * 0.3
    ).round(3)
    return df.sort_values("criticality_score", ascending=False).reset_index(drop=True)


def detect_cycles(G: nx.DiGraph) -> list:
    try:
        return list(nx.find_cycle(G))
    except nx.NetworkXNoCycle:
        return []


def dependency_depth(G: nx.DiGraph, service: str) -> int:
    """Longest path from service to a leaf dependency."""
    try:
        lengths = nx.single_source_shortest_path_length(G, service)
        return max(lengths.values()) if lengths else 0
    except Exception:
        return 0


if __name__ == "__main__":
    G = load_graph()
    print("Nodes:", list(G.nodes()))
    print("SPOFs:", single_points_of_failure(G))
    print("\nCriticality:")
    print(service_criticality(G).to_string())
