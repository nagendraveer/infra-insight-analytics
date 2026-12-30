# InfraInsight – IT Infrastructure Failure, Downtime & Dependency Analytics Platform

> A portfolio-ready, end-to-end data analytics platform that analyses server monitoring data, detects anomalies, maps service dependencies and estimates the financial impact of infrastructure failures.

**Author:** Nagendra Vernekar  
**GitHub:** [nagendraveer](https://github.com/nagendraveer)  
**Portfolio:** [nagendravernekar.netlify.app](https://nagendravernekar.netlify.app)  
**Suggested Repo:** `infra-insight-analytics`

---

## Project Overview

InfraInsight processes 50,000+ synthetic server monitoring records across 25 servers and 13 services over a 90-day window. It delivers actionable infrastructure intelligence through an 8-page interactive Streamlit dashboard with a professional dark enterprise theme.

> **Synthetic Data Disclosure:** All data in this project is entirely fictional and generated programmatically using Python with random seed 42. It is created solely for educational and portfolio demonstration purposes. No real infrastructure, company or user data is used.

---

## Business Problem

IT administrators, SRE teams and DevOps engineers need answers to:

- Which servers experience the highest number of failures?
- Which services have the highest downtime?
- Which servers demonstrate abnormal behaviour?
- Which services depend on other services?
- How does one service failure cascade to dependent services?
- Which services are single points of failure?
- What is the estimated financial impact of downtime?
- Which servers are underutilised?
- What recommendations can improve infrastructure reliability?

---

## Key Features

| Feature | Description |
|---|---|
| Synthetic Dataset | 50,000+ records, 25 servers, 13 services, 90 days, seed 42 |
| Data Cleaning Pipeline | Deduplication, invalid value fixing, missing value handling, feature engineering |
| Statistical Analysis | Pearson/Spearman correlation, Z-score, IQR, Mann-Whitney U tests |
| Anomaly Detection | Isolation Forest + Z-score + IQR ensemble, chronological train/test split |
| Service Dependency Graph | NetworkX blast radius, SPOF detection, criticality ranking |
| Reliability KPIs | MTTR, MTBF, Availability %, SLA compliance |
| Health Scoring | Weighted 0–100 score across 8 infrastructure factors |
| Business Impact | Financial loss estimation in INR with service revenue weights |
| What-If Simulator | Interactive failure scenario modelling with ROI calculation |
| SQL Analytics | 30 queries with CTEs, window functions, RANK, LAG, rolling averages |
| 8-Page Dashboard | Professional dark theme, global filters, Plotly charts |
| Automated Reports | Data quality, business insights, model evaluation |
| Unit Tests | 25+ pytest tests covering all analytics modules |

---

## Technology Stack

```
Python 3.12        Pandas 2.2      NumPy 1.26      SciPy 1.13
Scikit-learn 1.5   Plotly 5.22     Streamlit 1.36  NetworkX 3.3
SQLAlchemy 2.0     SQLite          MySQL (optional) joblib 1.4
Matplotlib 3.9     Seaborn 0.13    pytest 8.2       openpyxl 3.1
```

---

## Architecture

```mermaid
graph TD
    A[generate_dataset.py] -->|raw CSVs| B[data_cleaning.py]
    B -->|cleaned_metrics.csv| C[database.py]
    B --> D[anomaly_detection.py]
    B --> E[health_scoring.py]
    B --> F[statistical_analysis.py]
    C -->|infrastructure.db| G[SQL Analytics]
    D -->|anomaly_results.csv + model.pkl| H[Dashboard]
    E -->|server_health.csv| H
    F --> H
    I[downtime_analysis.py] --> H
    J[business_impact.py] --> H
    K[dependency_analysis.py] --> H
    L[recommendations.py] --> H
    H[app.py – Streamlit Dashboard – 8 Pages]
```

---

## Data Pipeline

```mermaid
flowchart LR
    RAW[Raw CSV\n50K+ records] --> CLEAN[Cleaning\nDedup·Fix·Fill·Engineer]
    CLEAN --> DB[(SQLite)]
    CLEAN --> ML[Anomaly Detection\nIF·Z-score·IQR]
    CLEAN --> STATS[Statistical Analysis]
    CLEAN --> HEALTH[Health Scoring]
    DB --> SQL[30 SQL Queries]
    ML --> DASH[Streamlit\n8-Page Dashboard]
    STATS --> DASH
    HEALTH --> DASH
    SQL --> DASH
    DEP[Dependency Graph\nNetworkX] --> DASH
    BIZ[Business Impact\nINR] --> DASH
```

---

## Dataset Description

| Property | Value |
|---|---|
| Total records | 50,000+ |
| Servers | 25 |
| Services | 13 |
| Observation period | 90 days (2024-01-01 to 2024-04-01) |
| Environments | Production, Development, Testing, Staging |
| Regions | us-east-1, us-west-2, eu-west-1, ap-south-1 |
| Injected quality issues | Missing values, duplicates, invalid percentages, inconsistent categories |
| Random seed | 42 |

---

## Database Schema

```sql
servers              (server_id PK, server_name, service_name, environment, ...)
incidents            (incident_id PK, server_id FK, service_name, severity, ...)
infrastructure_metrics (id PK, timestamp, server_id FK, cpu, memory, disk, ...)
service_dependencies (id PK, service, depends_on, dependency_type)
anomaly_results      (id PK, timestamp, server_id, if_anomaly, ensemble_anomaly, ...)
business_impact      (service_name PK, estimated_loss_inr, ...)
```

---

## Anomaly Detection Methodology

Three independent methods are used:

1. **Isolation Forest** — Unsupervised, trained on first 70% of chronologically ordered data. Contamination = 5%. StandardScaler fitted on training data only to prevent leakage.
2. **Z-Score** — Flags records where any feature exceeds 3 standard deviations from the mean.
3. **IQR** — Flags records outside Q1 − 1.5×IQR or Q3 + 1.5×IQR.
4. **Ensemble** — A record is anomalous when at least 2 of 3 methods agree.

Evaluation uses proxy labels (server_status=DOWN or incident_status=OPEN). These are not true ground-truth anomaly labels.

---

## Health Score Methodology

```
Health Score = Σ (normalised_metric × weight) × 100

Weights:
  CPU utilisation:    20%
  Memory utilisation: 20%
  Disk utilisation:   15%
  Network latency:    15%
  Packet loss:        10%
  Error rate:         10%
  Anomaly frequency:   5%
  Incident frequency:  5%
```

Classification: 90–100 Excellent | 75–89 Healthy | 60–74 Warning | 40–59 High Risk | 0–39 Critical

---

## Dashboard Pages

| Page | Key Content |
|---|---|
| Executive Overview | 10 KPIs, CPU/memory trend, incident timeline, severity donut, health gauge |
| Server Performance | Resource trends, scatter plot, utilisation heatmap, health ranking |
| Failure & Downtime | Incident timeline, MTTR/MTBF, SLA compliance, failure heatmap |
| Anomaly Detection | Three-method comparison, time-series chart, evaluation metrics |
| Dependency Analytics | Interactive graph, blast radius, SPOF table, criticality ranking |
| Business Impact | Loss by service/severity, monthly trend, underutilised servers |
| Failure Simulator | What-if controls, ROI calculation, comparison chart |
| Data Explorer | Dataset preview, search, missing value summary, CSV/Excel download |

---

## Installation – Windows

```bash
# 1. Clone the repository
git clone https://github.com/nagendraveer/infra-insight-analytics.git
cd infra-insight-analytics

# 2. Create virtual environment using Python 3.12
C:\Users\<username>\AppData\Local\Programs\Python\Python312\python.exe -m venv .venv

# 3. Activate
.venv\Scripts\activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run the pipeline (generates data, trains model, computes analytics)
python run_pipeline.py

# 6. Launch the dashboard
streamlit run app.py
# Open: http://localhost:8501
```

Or use the automated scripts:
```bash
setup.bat   # First-time setup
run.bat     # Launch dashboard
```

---

## MySQL Setup (Optional)

```bash
# 1. Create database
mysql -u root -p -e "CREATE DATABASE infrasight_db;"

# 2. Apply schema
mysql -u root -p infrasight_db < sql/schema.sql

# 3. Configure credentials
copy .env.example .env
# Edit .env with your MySQL credentials

# 4. Run pipeline with MySQL
python run_pipeline.py
```

---

## Running Tests

```bash
# Activate virtual environment first
.venv\Scripts\activate

# Run all tests
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_analytics.py -v
```

---

## Project Limitations

- Dataset is entirely synthetic — findings do not reflect real infrastructure behaviour
- Proxy labels used for anomaly evaluation are not true ground truth
- Financial estimates use simplified, configurable assumptions
- Dependency graph is static and does not reflect real-time service health
- No real-time data ingestion or alerting is implemented

---

## Future Enhancements

- Real-time monitoring with Prometheus/Grafana integration
- Predictive failure detection using LSTM or Prophet
- Automated alerting via email or Slack
- Deployment on AWS ECS with CI/CD pipeline
- User authentication for the dashboard
- PostgreSQL support

---

## License

MIT License – see [LICENSE](LICENSE)
