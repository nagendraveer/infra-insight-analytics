# InfraInsight – Architecture

## System Architecture

```mermaid
graph TD
    A[generate_dataset.py] -->|raw CSVs| B[data_cleaning.py]
    B -->|cleaned_metrics.csv| C[database.py]
    B -->|cleaned_metrics.csv| D[anomaly_detection.py]
    B -->|cleaned_metrics.csv| E[health_scoring.py]
    C -->|infrastructure.db| F[SQL Analytics]
    D -->|anomaly_results.csv + model.pkl| G[Dashboard]
    E -->|server_health.csv| G
    B --> H[statistical_analysis.py]
    H --> G
    I[downtime_analysis.py] --> G
    J[business_impact.py] --> G
    K[dependency_analysis.py] --> G
    L[recommendations.py] --> G
    G[app.py – Streamlit Dashboard]
```

## Data Pipeline

```mermaid
flowchart LR
    RAW[Raw CSV Files\n50,000+ records] --> CLEAN[Data Cleaning\nDedup · Fix · Fill · Engineer]
    CLEAN --> DB[(SQLite DB)]
    CLEAN --> ML[Anomaly Detection\nIsolation Forest · Z-score · IQR]
    CLEAN --> STATS[Statistical Analysis\nCorrelation · Hypothesis Tests]
    CLEAN --> HEALTH[Health Scoring\nWeighted 0-100]
    DB --> SQL[30 SQL Queries]
    ML --> DASH[Streamlit Dashboard\n8 Pages]
    STATS --> DASH
    HEALTH --> DASH
    SQL --> DASH
    DEP[Dependency Graph\nNetworkX] --> DASH
    BIZ[Business Impact\nINR Estimates] --> DASH
```

## Technology Stack

| Layer | Technology |
|---|---|
| Data Generation | Python · NumPy · Pandas |
| Data Cleaning | Pandas · NumPy |
| Database | SQLite · SQLAlchemy · PyMySQL (MySQL optional) |
| Statistical Analysis | SciPy · Pandas |
| Machine Learning | Scikit-learn · joblib |
| Graph Analytics | NetworkX |
| Visualisation | Plotly · Matplotlib · Seaborn |
| Dashboard | Streamlit |
| Testing | pytest |
| Documentation | Markdown · Jupyter |
