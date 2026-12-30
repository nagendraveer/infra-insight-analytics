# InfraInsight – Project Explanation Guide

---

## 30-Second Explanation

"InfraInsight is a data analytics platform I built to analyse IT infrastructure failures and downtime. It processes 50,000 synthetic server monitoring records, detects anomalies using machine learning, maps service dependencies to find cascading failure risks, and estimates the financial impact of outages — all presented through an interactive Streamlit dashboard."

---

## 1-Minute Explanation

"InfraInsight is an end-to-end data analytics project that simulates how a real SRE or DevOps team would analyse infrastructure health. I generated a realistic synthetic dataset of 50,000 monitoring records across 25 servers and 13 services over 90 days. The pipeline cleans the data, engineers features like rolling averages and health scores, runs three anomaly detection methods including Isolation Forest, and calculates reliability KPIs like MTTR, MTBF and availability. The service dependency graph built with NetworkX identifies which services are single points of failure and calculates the blast radius of any outage. A What-If Simulator lets users model the financial impact of a failure scenario and calculate the ROI of preventive maintenance. Everything is presented in an 8-page Streamlit dashboard with a dark enterprise theme."

---

## 2-Minute Technical Explanation

"The project is structured in four layers.

The data layer generates a synthetic dataset using NumPy with seed 42 for reproducibility. I intentionally inject data quality issues — missing values, duplicates, invalid percentages and inconsistent categories — to demonstrate a realistic cleaning pipeline. The cleaning module in `data_cleaning.py` handles each issue separately and generates a data quality report.

The analytics layer has six modules. `statistical_analysis.py` runs Pearson and Spearman correlations and Mann-Whitney U tests to compare metrics during incidents versus normal periods. `anomaly_detection.py` trains an Isolation Forest on the first 70% of chronologically ordered data to prevent leakage, then evaluates on the remaining 30% using proxy labels. `downtime_analysis.py` merges overlapping incident intervals before calculating availability to avoid double-counting. `health_scoring.py` uses eight weighted factors to produce a 0–100 health score per server. `business_impact.py` estimates financial losses using service-specific revenue weights. `dependency_analysis.py` uses NetworkX to build a directed graph where A→B means A depends on B, then traverses the reverse graph to find all services affected when a node fails.

The database layer loads all processed data into SQLite using SQLAlchemy, with MySQL support via environment variables. I wrote 30 SQL queries demonstrating joins, CTEs, window functions, RANK, DENSE_RANK, LAG and rolling averages.

The presentation layer is an 8-page Streamlit dashboard with global filters for date range, environment, service and severity. All charts use Plotly with a consistent dark enterprise theme."

---

## Complete Project Workflow

```
1. python run_pipeline.py
   ├── generate_dataset.py    → data/raw/*.csv
   ├── data_cleaning.py       → data/processed/cleaned_metrics.csv
   ├── database.py            → data/infrastructure.db
   ├── anomaly_detection.py   → data/processed/anomaly_results.csv
   │                            models/isolation_forest.pkl
   ├── health_scoring.py      → data/processed/server_health.csv
   ├── business_impact.py     → data/processed/business_impact.csv
   └── recommendations.py     → reports/business_insights.md

2. streamlit run app.py
   └── Loads all processed files → 8-page dashboard
```

---

## Explanation of Every Major Python File

| File | Purpose |
|---|---|
| `config.py` | Central configuration — all thresholds, weights, paths |
| `run_pipeline.py` | Orchestrates all phases in order |
| `app.py` | Streamlit entry point, caching, sidebar filters, page routing |
| `generate_dataset.py` | Synthetic data with realistic patterns and injected quality issues |
| `data_cleaning.py` | Cleaning pipeline + feature engineering + quality report |
| `database.py` | SQLite/MySQL loader using SQLAlchemy |
| `statistical_analysis.py` | Descriptive stats, correlations, hypothesis tests |
| `anomaly_detection.py` | Isolation Forest + Z-score + IQR + ensemble |
| `dependency_analysis.py` | NetworkX graph, blast radius, SPOF, criticality |
| `downtime_analysis.py` | MTTR, MTBF, availability, SLA compliance |
| `health_scoring.py` | Weighted server health score 0–100 |
| `business_impact.py` | Financial loss estimation in INR |
| `recommendations.py` | Rule-based recommendation engine |
| `visualizations.py` | Reusable Plotly chart builders |
| `exploratory_analysis.py` | EDA helper functions |

---

## Explanation of Important SQL Queries

**Query 13 – Server Availability:**
Uses a CTE to calculate total observation minutes (90 days × 24 × 60), then subtracts per-server downtime to compute availability percentage. A CASE WHEN classifies each server as SLA-compliant or in breach.

**Query 22 – Rank by Downtime:**
Uses `RANK() OVER (ORDER BY SUM(duration_minutes) DESC)` to rank servers without needing a subquery. This is a window function that operates across the grouped result.

**Query 23 – Month-over-Month Comparison:**
Uses `LAG(incident_count) OVER (ORDER BY month)` to access the previous month's value in the same row, enabling direct comparison without a self-join.

**Query 24 – Cumulative Downtime:**
Uses `SUM(...) OVER (PARTITION BY service_name ORDER BY date)` as a running total per service, showing how downtime accumulates over time.

---

## Explanation of Mathematical Formulas

**Availability:**
`(Total Minutes - Downtime Minutes) / Total Minutes × 100`
Overlapping incidents are merged before summing downtime to avoid double-counting.

**MTTR:**
`Sum of all incident durations / Number of resolved incidents`
Measures how quickly the team recovers from failures.

**MTBF:**
`Total observation time / Number of failures`
Measures how long the system runs between failures. Higher is better.

**Health Score:**
`Σ (normalised_metric × weight) × 100`
Each metric is normalised to 0–1 against its critical threshold, then multiplied by its documented weight. Weights sum to 1.0.

**Blast Radius:**
Reverse graph traversal from the failed node using `nx.descendants(G.reverse(), node)`. Returns all nodes that have a path to the failed node in the original graph.

**Financial Loss:**
`Downtime Minutes × Revenue per Minute × Service Revenue Weight`
Service weights reflect relative business criticality and are documented in `business_impact.py`.

---

## Explanation of Dashboard Pages

| Page | Key Content |
|---|---|
| Executive Overview | 10 KPI cards, CPU/memory trend, incident timeline, severity donut, health gauge |
| Server Performance | Resource trends, CPU vs memory scatter, utilisation heatmap, health ranking |
| Failure & Downtime | Incident timeline, category breakdown, MTTR comparison, SLA table |
| Anomaly Detection | Three-method comparison, time-series chart, score distribution, evaluation metrics |
| Dependency Analytics | Interactive NetworkX graph, blast radius, SPOF table, criticality ranking |
| Business Impact | Loss by service/severity, monthly trend, underutilised servers |
| Failure Simulator | What-if controls, financial comparison chart, ROI, dynamic recommendations |
| Data Explorer | Dataset preview, search, missing value summary, CSV/Excel download |

---

## Machine Learning Methodology

1. Load cleaned metrics and sort chronologically
2. Select 9 infrastructure features (no target leakage)
3. Split: first 70% for training, last 30% for evaluation
4. Fit StandardScaler on training data only
5. Train Isolation Forest with contamination=0.05
6. Score all records; flag scores below threshold as anomalies
7. Run Z-score (threshold=3) and IQR (multiplier=1.5) independently
8. Ensemble: anomaly if ≥2 methods agree
9. Evaluate against proxy labels (server DOWN or incident OPEN)
10. Save model with joblib

---

## Dependency Algorithm

```python
# A → B means A depends on B
# If B fails, find all services that depend on B (directly or indirectly)

reverse_graph = G.reverse()
affected = nx.descendants(reverse_graph, failed_service)
# affected = all nodes that have a path TO failed_service in original graph
```

The blast radius is the count of affected services divided by total services.

---

## 5-Minute Demo Script

**[0:00–0:30] Introduction**
"This is InfraInsight, an IT infrastructure analytics platform I built to demonstrate end-to-end data analytics. It analyses 50,000 synthetic monitoring records across 25 servers."

**[0:30–1:30] Executive Overview**
"The overview page shows 10 KPIs. Availability is 99.8%, MTTR is around 120 minutes, and the estimated financial loss from downtime is shown in INR. The CPU trend chart shows business-hour peaks, and the incident timeline shows daily failure patterns."

**[1:30–2:30] Anomaly Detection**
"The anomaly detection page compares three methods. Isolation Forest detected about 2,500 anomalies — roughly 5% of records. The ensemble method, which requires two of three methods to agree, is more conservative and reduces false positives."

**[2:30–3:30] Dependency Analytics**
"This is the most unique feature. The dependency graph shows how services connect. If I select MySQL Database, you can see it has a blast radius of 4 services — Payment Service, Inventory Service, User Management and Backend Application all depend on it. MySQL is a single point of failure."

**[3:30–4:30] Failure Simulator**
"The What-If Simulator lets me model a scenario. If MySQL fails for 60 minutes with ₹5,000 revenue per minute, the estimated loss is ₹21,000. If I invest ₹50,000 in preventive maintenance with 70% effectiveness, the ROI is positive."

**[4:30–5:00] Closing**
"The project demonstrates data cleaning, statistical analysis, SQL with window functions, machine learning, graph analytics and business impact analysis — all in one platform. The code is modular, well-documented and ready for GitHub."
