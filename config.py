"""
InfraInsight – Central configuration.
All thresholds, weights and assumptions are documented here.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Paths ──────────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent
DATA_DIR   = BASE_DIR / "data"
RAW_DIR    = DATA_DIR / "raw"
PROC_DIR   = DATA_DIR / "processed"
MODEL_DIR  = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"
SQL_DIR    = BASE_DIR / "sql"
DOCS_DIR   = BASE_DIR / "docs"

DB_PATH    = DATA_DIR / "infrastructure.db"

# ── Raw files ──────────────────────────────────────────────────────────────
RAW_METRICS     = RAW_DIR  / "infrastructure_metrics.csv"
RAW_INCIDENTS   = RAW_DIR  / "incidents.csv"
RAW_SERVERS     = RAW_DIR  / "servers.csv"
RAW_DEPS        = RAW_DIR  / "service_dependencies.csv"

# ── Processed files ────────────────────────────────────────────────────────
CLEAN_METRICS   = PROC_DIR / "cleaned_metrics.csv"
ANOMALY_RESULTS = PROC_DIR / "anomaly_results.csv"
SERVER_HEALTH   = PROC_DIR / "server_health.csv"
BUSINESS_IMPACT = PROC_DIR / "business_impact.csv"

MODEL_PATH      = MODEL_DIR / "isolation_forest.pkl"

# ── MySQL (optional) ───────────────────────────────────────────────────────
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASS = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DB   = os.getenv("MYSQL_DATABASE", "infrasight_db")

# ── Dataset generation ─────────────────────────────────────────────────────
RANDOM_SEED   = 42
N_RECORDS     = 50_000
N_DAYS        = 90
N_SERVERS     = 25

# ── SLA targets (%) ───────────────────────────────────────────────────────
SLA_TARGETS = {
    "99.99": 99.99,
    "99.9":  99.9,
    "99.5":  99.5,
    "99.0":  99.0,
}
DEFAULT_SLA = 99.9

# ── Health score weights (must sum to 1.0) ─────────────────────────────────
HEALTH_WEIGHTS = {
    "cpu":             0.20,
    "memory":          0.20,
    "disk":            0.15,
    "latency":         0.15,
    "packet_loss":     0.10,
    "error_rate":      0.10,
    "anomaly_freq":    0.05,
    "incident_freq":   0.05,
}

# ── Resource thresholds ────────────────────────────────────────────────────
CPU_WARN      = 75
CPU_CRIT      = 85
MEM_WARN      = 75
MEM_CRIT      = 85
DISK_WARN     = 80
DISK_CRIT     = 90
LATENCY_WARN  = 150   # ms
LATENCY_CRIT  = 300   # ms
PACKET_WARN   = 1.0   # %
PACKET_CRIT   = 3.0   # %
ERROR_WARN    = 2.0   # %
ERROR_CRIT    = 5.0   # %

# ── Underutilisation thresholds ────────────────────────────────────────────
UNDERUTIL_CPU  = 20   # avg cpu below this
UNDERUTIL_MEM  = 30   # avg mem below this
UNDERUTIL_DAYS = 7    # minimum observation days

# ── Anomaly detection ──────────────────────────────────────────────────────
IF_CONTAMINATION  = 0.05   # expected anomaly fraction
IF_N_ESTIMATORS   = 100
ZSCORE_THRESHOLD  = 3.0
IQR_MULTIPLIER    = 1.5

# ── Business / financial ───────────────────────────────────────────────────
# Assumptions: synthetic estimates in INR
DEFAULT_REVENUE_PER_MIN_INR = 5_000   # per minute across all services
CURRENCY = "INR"
