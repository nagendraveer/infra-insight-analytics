"""
generate_dataset.py
Generates synthetic infrastructure monitoring data for InfraInsight.
All data is fictional and created for educational / portfolio purposes only.
Random seed 42 ensures full reproducibility.
"""
import numpy as np
import pandas as pd
from pathlib import Path
import sys, os

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (RAW_DIR, RANDOM_SEED, N_RECORDS, N_DAYS, N_SERVERS,
                    RAW_METRICS, RAW_INCIDENTS, RAW_SERVERS, RAW_DEPS)

rng = np.random.default_rng(RANDOM_SEED)

# ── Static reference data ──────────────────────────────────────────────────
SERVICES = [
    "API Gateway", "Authentication Service", "User Management Service",
    "Payment Service", "Order Management Service", "Inventory Service",
    "Notification Service", "MySQL Database", "Redis Cache",
    "Load Balancer", "Frontend Application", "Backend Application",
    "Logging Service",
]

ENVIRONMENTS = ["Production", "Development", "Testing", "Staging"]
REGIONS      = ["us-east-1", "us-west-2", "eu-west-1", "ap-south-1"]
OS_LIST      = ["Ubuntu 22.04", "CentOS 8", "RHEL 9", "Debian 11", "Windows Server 2022"]
CRITICALITY  = ["Critical", "High", "Medium", "Low"]

INCIDENT_CATEGORIES = [
    "Hardware Failure", "Software Bug", "Network Issue",
    "Resource Exhaustion", "Security Incident", "Configuration Error",
    "Planned Maintenance", "Database Failure", "Dependency Failure",
]
SEVERITIES = ["Critical", "High", "Medium", "Low"]
RECOVERY_ACTIONS = [
    "Server Restart", "Service Restart", "Failover", "Rollback",
    "Patch Applied", "Configuration Fix", "Manual Intervention",
    "Auto-Healing", "Capacity Scaling",
]
ROOT_CAUSES = [
    "Memory Leak", "CPU Overload", "Disk Full", "Network Congestion",
    "DB Connection Exhaustion", "Misconfiguration", "Hardware Fault",
    "Software Bug", "DDoS Attack", "Dependency Timeout",
]

# ── Build server catalogue ─────────────────────────────────────────────────
def _build_servers() -> pd.DataFrame:
    rows = []
    for i in range(1, N_SERVERS + 1):
        svc = SERVICES[(i - 1) % len(SERVICES)]
        env = ENVIRONMENTS[(i - 1) % len(ENVIRONMENTS)]
        rows.append({
            "server_id":   f"SRV-{i:03d}",
            "server_name": f"server-{i:03d}",
            "service_name": svc,
            "environment":  env,
            "region":       REGIONS[(i - 1) % len(REGIONS)],
            "operating_system": OS_LIST[(i - 1) % len(OS_LIST)],
            "criticality_level": CRITICALITY[(i - 1) % len(CRITICALITY)],
            "hourly_cost_inr": rng.integers(200, 1500),
        })
    return pd.DataFrame(rows)

# ── Time-series helpers ────────────────────────────────────────────────────
def _business_hour_factor(hour: np.ndarray) -> np.ndarray:
    """Returns a multiplier 0.5–1.5 based on hour of day."""
    factor = np.ones_like(hour, dtype=float)
    factor[(hour >= 9) & (hour <= 18)] = 1.4
    factor[(hour >= 19) & (hour <= 22)] = 1.1
    factor[(hour >= 0) & (hour <= 5)]   = 0.5
    return factor

def _weekend_factor(dow: np.ndarray) -> np.ndarray:
    return np.where(dow >= 5, 0.6, 1.0)

# ── Main metric generator ──────────────────────────────────────────────────
def generate_metrics(servers: pd.DataFrame) -> pd.DataFrame:
    start = pd.Timestamp("2024-01-01")
    end   = start + pd.Timedelta(days=N_DAYS)
    # Distribute records across servers proportionally
    records_per_server = N_RECORDS // N_SERVERS
    all_rows = []

    for _, srv in servers.iterrows():
        n = records_per_server
        timestamps = pd.date_range(start, end, periods=n)
        hour = timestamps.hour.to_numpy()
        dow  = timestamps.dayofweek.to_numpy()
        bh   = _business_hour_factor(hour)
        wf   = _weekend_factor(dow)
        load = bh * wf  # combined load factor

        # Base CPU with gradual drift + spikes
        cpu_base = rng.uniform(20, 55, n)
        cpu_spike = rng.random(n) < 0.03   # 3% chance of spike
        cpu = np.clip(cpu_base * load + cpu_spike * rng.uniform(30, 45, n), 0, 100)

        # Memory with gradual leak pattern
        mem_base = rng.uniform(30, 60, n)
        leak = np.linspace(0, rng.uniform(0, 20), n)
        mem = np.clip(mem_base + leak + rng.normal(0, 3, n), 0, 100)

        # Disk slowly fills
        disk_base = rng.uniform(20, 70)
        disk = np.clip(disk_base + np.linspace(0, rng.uniform(5, 25), n)
                       + rng.normal(0, 1, n), 0, 100)

        # Network latency correlated with load
        latency_base = rng.uniform(10, 80, n)
        latency = np.clip(latency_base * load + rng.normal(0, 10, n), 1, 2000)

        net_in  = np.clip(rng.uniform(1, 50, n) * load, 0, 1000)
        net_out = np.clip(net_in * rng.uniform(0.3, 0.8, n), 0, 1000)

        packet_loss = np.clip(rng.exponential(0.3, n), 0, 20)

        # Response time correlated with CPU and latency
        resp_time = np.clip(50 + cpu * 2 + latency * 0.5
                            + rng.normal(0, 20, n), 1, 10000)

        req_count = np.clip(
            (rng.integers(100, 5000, n) * load).astype(int), 0, 50000)
        error_count = np.clip(
            (req_count * rng.uniform(0, 0.08, n)).astype(int), 0, req_count)
        error_rate = np.where(req_count > 0,
                              error_count / req_count * 100, 0.0)

        active_conn = np.clip(
            (rng.integers(10, 500, n) * load).astype(int), 0, 5000)
        disk_io = np.clip(rng.uniform(1, 100, n) * load, 0, 500)

        # Server status: mostly UP, occasionally DOWN/MAINTENANCE
        status_rand = rng.random(n)
        server_status = np.where(status_rand < 0.02, "DOWN",
                        np.where(status_rand < 0.04, "MAINTENANCE", "UP"))

        # Incident flags
        inc_rand = rng.random(n)
        incident_status = np.where(inc_rand < 0.015, "OPEN",
                          np.where(inc_rand < 0.025, "RESOLVED", "NONE"))
        incident_id = [
            f"INC-{rng.integers(1000,9999)}" if s != "NONE" else None
            for s in incident_status
        ]
        downtime = np.where(server_status == "DOWN",
                            rng.integers(5, 120, n), 0)

        cost = float(srv["hourly_cost_inr"])

        df = pd.DataFrame({
            "timestamp":                  timestamps,
            "server_id":                  srv["server_id"],
            "server_name":                srv["server_name"],
            "service_name":               srv["service_name"],
            "environment":                srv["environment"],
            "region":                     srv["region"],
            "operating_system":           srv["operating_system"],
            "cpu_usage_percent":          np.round(cpu, 2),
            "memory_usage_percent":       np.round(mem, 2),
            "disk_usage_percent":         np.round(disk, 2),
            "network_latency_ms":         np.round(latency, 2),
            "network_in_mbps":            np.round(net_in, 2),
            "network_out_mbps":           np.round(net_out, 2),
            "packet_loss_percent":        np.round(packet_loss, 3),
            "response_time_ms":           np.round(resp_time, 2),
            "request_count":              req_count,
            "error_count":                error_count,
            "error_rate_percent":         np.round(error_rate, 3),
            "active_connections":         active_conn,
            "disk_io_mbps":               np.round(disk_io, 2),
            "server_status":              server_status,
            "incident_status":            incident_status,
            "incident_id":                incident_id,
            "downtime_minutes":           downtime,
            "hourly_infrastructure_cost_inr": cost,
            "criticality_level":          srv["criticality_level"],
        })
        all_rows.append(df)

    metrics = pd.concat(all_rows, ignore_index=True)

    # ── Inject controlled data quality issues ─────────────────────────────
    n_total = len(metrics)
    # Missing values (~1%)
    for col in ["cpu_usage_percent", "memory_usage_percent",
                "network_latency_ms", "response_time_ms"]:
        idx = rng.choice(n_total, size=int(n_total * 0.01), replace=False)
        metrics.loc[idx, col] = np.nan

    # Duplicate rows (~0.5%)
    dup_idx = rng.choice(n_total, size=int(n_total * 0.005), replace=False)
    metrics = pd.concat([metrics, metrics.iloc[dup_idx]], ignore_index=True)

    # Invalid percentage values
    bad_idx = rng.choice(len(metrics), size=50, replace=False)
    metrics.loc[bad_idx, "cpu_usage_percent"] = rng.uniform(101, 150, 50)

    # Inconsistent categorical values
    cat_idx = rng.choice(len(metrics), size=30, replace=False)
    metrics.loc[cat_idx, "environment"] = metrics.loc[
        cat_idx, "environment"].str.lower()

    # Mixed timestamp format (store as string for a few rows)
    ts_idx = rng.choice(len(metrics), size=20, replace=False)
    metrics.loc[ts_idx, "timestamp"] = metrics.loc[
        ts_idx, "timestamp"].dt.strftime("%d/%m/%Y %H:%M")

    return metrics.sample(frac=1, random_state=RANDOM_SEED).reset_index(drop=True)


# ── Incident generator ─────────────────────────────────────────────────────
def generate_incidents(servers: pd.DataFrame) -> pd.DataFrame:
    rng2 = np.random.default_rng(RANDOM_SEED + 1)
    start = pd.Timestamp("2024-01-01")
    rows = []
    inc_id = 1
    parent_ids = []

    for _, srv in servers.iterrows():
        n_inc = rng2.integers(5, 25)
        for _ in range(n_inc):
            inc_start = start + pd.Timedelta(
                minutes=int(rng2.integers(0, N_DAYS * 24 * 60)))
            duration  = int(rng2.integers(5, 480))
            inc_end   = inc_start + pd.Timedelta(minutes=duration)
            sev       = rng2.choice(SEVERITIES, p=[0.15, 0.30, 0.35, 0.20])
            parent    = rng2.choice(parent_ids) if parent_ids and rng2.random() < 0.2 else None
            rows.append({
                "incident_id":         f"INC-{inc_id:05d}",
                "server_id":           srv["server_id"],
                "service_name":        srv["service_name"],
                "incident_start":      inc_start,
                "incident_end":        inc_end,
                "duration_minutes":    duration,
                "severity":            sev,
                "incident_category":   rng2.choice(INCIDENT_CATEGORIES),
                "simulated_root_cause":rng2.choice(ROOT_CAUSES),
                "recovery_action":     rng2.choice(RECOVERY_ACTIONS),
                "affected_users":      int(rng2.integers(10, 50000)),
                "parent_incident_id":  parent,
            })
            parent_ids.append(f"INC-{inc_id:05d}")
            inc_id += 1

    return pd.DataFrame(rows)


# ── Service dependency map ─────────────────────────────────────────────────
def generate_dependencies() -> pd.DataFrame:
    deps = [
        ("Frontend Application",      "API Gateway",               "mandatory"),
        ("API Gateway",                "Authentication Service",     "mandatory"),
        ("API Gateway",                "Order Management Service",   "mandatory"),
        ("API Gateway",                "User Management Service",    "optional"),
        ("Order Management Service",   "Payment Service",           "mandatory"),
        ("Order Management Service",   "Inventory Service",         "mandatory"),
        ("Order Management Service",   "Notification Service",      "optional"),
        ("Payment Service",            "MySQL Database",            "mandatory"),
        ("Authentication Service",     "Redis Cache",               "mandatory"),
        ("Inventory Service",          "MySQL Database",            "mandatory"),
        ("User Management Service",    "MySQL Database",            "mandatory"),
        ("Backend Application",        "MySQL Database",            "mandatory"),
        ("Backend Application",        "Redis Cache",               "optional"),
        ("Logging Service",            "MySQL Database",            "optional"),
        ("Load Balancer",              "Frontend Application",      "mandatory"),
        ("Load Balancer",              "Backend Application",       "mandatory"),
        ("Notification Service",       "Redis Cache",               "optional"),
    ]
    return pd.DataFrame(deps, columns=["service", "depends_on", "dependency_type"])


# ── Entry point ────────────────────────────────────────────────────────────
def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    print("Generating server catalogue …")
    servers = _build_servers()
    servers.to_csv(RAW_SERVERS, index=False)
    print(f"  Servers: {len(servers)}")

    print("Generating infrastructure metrics …")
    metrics = generate_metrics(servers)
    metrics.to_csv(RAW_METRICS, index=False)
    print(f"  Metric records: {len(metrics):,}")

    print("Generating incidents …")
    incidents = generate_incidents(servers)
    incidents.to_csv(RAW_INCIDENTS, index=False)
    print(f"  Incidents: {len(incidents):,}")

    print("Generating service dependencies …")
    deps = generate_dependencies()
    deps.to_csv(RAW_DEPS, index=False)
    print(f"  Dependency edges: {len(deps)}")

    print("Dataset generation complete.")


if __name__ == "__main__":
    main()
