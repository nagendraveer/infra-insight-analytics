# Data Dictionary – InfraInsight

## infrastructure_metrics (cleaned_metrics.csv)

| Column | Type | Description |
|---|---|---|
| timestamp | datetime | Observation timestamp |
| server_id | string | Unique server identifier (SRV-001 to SRV-025) |
| server_name | string | Human-readable server name |
| service_name | string | Service running on the server |
| environment | string | Production / Development / Testing / Staging |
| region | string | AWS-style region code |
| operating_system | string | OS name and version |
| cpu_usage_percent | float | CPU utilisation 0–100% |
| memory_usage_percent | float | RAM utilisation 0–100% |
| disk_usage_percent | float | Disk utilisation 0–100% |
| network_latency_ms | float | Round-trip network latency in milliseconds |
| network_in_mbps | float | Inbound network throughput Mbps |
| network_out_mbps | float | Outbound network throughput Mbps |
| packet_loss_percent | float | Percentage of packets lost 0–100% |
| response_time_ms | float | Application response time in milliseconds |
| request_count | int | Number of requests in the monitoring interval |
| error_count | int | Number of failed requests |
| error_rate_percent | float | error_count / request_count × 100 |
| active_connections | int | Current active TCP connections |
| disk_io_mbps | float | Disk I/O throughput Mbps |
| server_status | string | UP / DOWN / MAINTENANCE |
| incident_status | string | NONE / OPEN / RESOLVED |
| incident_id | string | Associated incident ID (nullable) |
| downtime_minutes | int | Minutes of downtime in this interval |
| hourly_infrastructure_cost_inr | float | Hourly server cost in INR |
| criticality_level | string | Critical / High / Medium / Low |
| hour | int | Hour of day 0–23 (engineered) |
| day | int | Day of month (engineered) |
| month | int | Month number (engineered) |
| day_of_week | int | 0=Monday … 6=Sunday (engineered) |
| is_weekend | int | 1 if Saturday or Sunday (engineered) |
| is_business_hour | int | 1 if hour 9–18 (engineered) |
| cpu_rolling_avg | float | 10-observation rolling mean CPU per server |
| memory_rolling_avg | float | 10-observation rolling mean memory per server |
| latency_rolling_avg | float | 10-observation rolling mean latency per server |
| rolling_error_rate | float | 10-observation rolling mean error rate per server |
| resource_utilization_score | float | Weighted composite: CPU×0.35 + MEM×0.35 + DISK×0.30 |
| server_health_score | float | Inverted utilisation health score 0–100 |
| risk_level | string | Critical / High Risk / Warning / Healthy / Excellent |

## incidents.csv

| Column | Type | Description |
|---|---|---|
| incident_id | string | Unique incident identifier |
| server_id | string | Affected server |
| service_name | string | Affected service |
| incident_start | datetime | Incident start time |
| incident_end | datetime | Incident end time |
| duration_minutes | int | Total incident duration |
| severity | string | Critical / High / Medium / Low |
| incident_category | string | Type of incident |
| simulated_root_cause | string | Synthetic root cause label |
| recovery_action | string | Action taken to resolve |
| affected_users | int | Estimated number of affected users |
| parent_incident_id | string | Parent incident for cascading failures (nullable) |

## service_dependencies.csv

| Column | Type | Description |
|---|---|---|
| service | string | Dependent service (A depends on B) |
| depends_on | string | Required service |
| dependency_type | string | mandatory / optional |

## anomaly_results.csv

| Column | Type | Description |
|---|---|---|
| timestamp | datetime | Observation timestamp |
| server_id | string | Server identifier |
| service_name | string | Service name |
| if_anomaly | int | 1 = anomaly detected by Isolation Forest |
| if_score | float | Isolation Forest decision score (lower = more anomalous) |
| zscore_anomaly | int | 1 = anomaly detected by Z-score |
| iqr_anomaly | int | 1 = anomaly detected by IQR |
| ensemble_anomaly | int | 1 = anomaly detected by ≥2 methods |
| proxy_label | int | 1 = server DOWN or incident OPEN (proxy ground truth) |

## server_health.csv

| Column | Type | Description |
|---|---|---|
| server_id | string | Server identifier |
| health_score | float | Weighted health score 0–100 |
| health_category | string | Excellent / Healthy / Warning / High Risk / Critical |
| top_risk_factor | string | The metric contributing most to health degradation |
| avg_cpu | float | Average CPU utilisation |
| avg_mem | float | Average memory utilisation |
| avg_disk | float | Average disk utilisation |
| avg_latency | float | Average network latency |
| anomaly_rate | float | Fraction of records flagged as anomalies |
| incident_rate | float | Fraction of records with active incidents |
