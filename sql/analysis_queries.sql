-- analysis_queries.sql
-- 30 analytical SQL queries for InfraInsight
-- Compatible with both MySQL and SQLite

-- 1. Total server count
-- Business: How many servers are being monitored?
SELECT COUNT(DISTINCT server_id) AS total_servers
FROM infrastructure_metrics;

-- 2. Total incident count
-- Business: How many incidents occurred in the observation period?
SELECT COUNT(*) AS total_incidents FROM incidents;

-- 3. Total downtime in minutes (non-overlapping per server)
-- Business: What is the total infrastructure downtime?
SELECT server_id,
       SUM(duration_minutes) AS total_downtime_min
FROM incidents
GROUP BY server_id
ORDER BY total_downtime_min DESC;

-- 4. Average CPU utilisation by service
-- Business: Which services consume the most CPU?
SELECT service_name,
       ROUND(AVG(cpu_usage_percent), 2) AS avg_cpu
FROM infrastructure_metrics
GROUP BY service_name
ORDER BY avg_cpu DESC;

-- 5. Average memory utilisation by service
SELECT service_name,
       ROUND(AVG(memory_usage_percent), 2) AS avg_memory
FROM infrastructure_metrics
GROUP BY service_name
ORDER BY avg_memory DESC;

-- 6. Top 10 servers by total downtime
-- Business: Which servers need the most attention?
SELECT i.server_id, s.server_name, s.service_name,
       SUM(i.duration_minutes) AS total_downtime_min
FROM incidents i
LEFT JOIN servers s ON i.server_id = s.server_id
GROUP BY i.server_id, s.server_name, s.service_name
ORDER BY total_downtime_min DESC
LIMIT 10;

-- 7. Top 10 services by incident count
SELECT service_name,
       COUNT(*) AS incident_count
FROM incidents
GROUP BY service_name
ORDER BY incident_count DESC
LIMIT 10;

-- 8. Highest latency servers (avg)
SELECT server_id,
       ROUND(AVG(network_latency_ms), 2) AS avg_latency_ms
FROM infrastructure_metrics
GROUP BY server_id
ORDER BY avg_latency_ms DESC
LIMIT 10;

-- 9. Monthly downtime trends
-- Business: Is downtime improving or worsening over time?
SELECT strftime('%Y-%m', incident_start) AS month,
       COUNT(*)                          AS incident_count,
       SUM(duration_minutes)             AS total_downtime_min
FROM incidents
GROUP BY month
ORDER BY month;

-- 10. Daily incident trends
SELECT DATE(incident_start) AS incident_date,
       COUNT(*)              AS incident_count
FROM incidents
GROUP BY incident_date
ORDER BY incident_date;

-- 11. Environment-wise failure analysis
SELECT s.environment,
       COUNT(i.incident_id)      AS incident_count,
       SUM(i.duration_minutes)   AS total_downtime_min,
       ROUND(AVG(i.duration_minutes), 2) AS avg_duration_min
FROM incidents i
LEFT JOIN servers s ON i.server_id = s.server_id
GROUP BY s.environment
ORDER BY incident_count DESC;

-- 12. Critical incident analysis
SELECT service_name, COUNT(*) AS critical_count,
       SUM(duration_minutes)  AS critical_downtime_min,
       AVG(affected_users)    AS avg_affected_users
FROM incidents
WHERE severity = 'Critical'
GROUP BY service_name
ORDER BY critical_count DESC;

-- 13. Server availability percentage
-- Business: Which servers meet the 99.9% SLA?
WITH obs AS (
    SELECT 90 * 24 * 60 AS total_min  -- 90-day observation window
),
downtime AS (
    SELECT server_id, SUM(duration_minutes) AS dt_min
    FROM incidents
    GROUP BY server_id
)
SELECT d.server_id,
       ROUND((o.total_min - d.dt_min) / o.total_min * 100, 4) AS availability_pct,
       CASE WHEN (o.total_min - d.dt_min) / o.total_min * 100 >= 99.9
            THEN 'Compliant' ELSE 'Breach' END AS sla_status
FROM downtime d, obs o
ORDER BY availability_pct;

-- 14. Mean Time to Recovery (MTTR) by service
SELECT service_name,
       ROUND(AVG(duration_minutes), 2) AS mttr_min,
       COUNT(*)                        AS incident_count
FROM incidents
GROUP BY service_name
ORDER BY mttr_min DESC;

-- 15. Mean Time Between Failures (MTBF) by server
-- MTBF = observation_period / number_of_failures
WITH failures AS (
    SELECT server_id, COUNT(*) AS n_failures
    FROM incidents
    GROUP BY server_id
)
SELECT server_id,
       ROUND(90.0 * 24 * 60 / n_failures, 2) AS mtbf_min,
       n_failures
FROM failures
ORDER BY mtbf_min;

-- 16. Most frequent incident categories
SELECT incident_category,
       COUNT(*) AS count,
       ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM incidents), 2) AS pct
FROM incidents
GROUP BY incident_category
ORDER BY count DESC;

-- 17. Underutilised servers (avg CPU < 20% AND avg MEM < 30%)
SELECT server_id,
       ROUND(AVG(cpu_usage_percent), 2)    AS avg_cpu,
       ROUND(AVG(memory_usage_percent), 2) AS avg_mem
FROM infrastructure_metrics
GROUP BY server_id
HAVING avg_cpu < 20 AND avg_mem < 30
ORDER BY avg_cpu;

-- 18. Servers exceeding CPU threshold (>85%)
SELECT server_id,
       ROUND(AVG(cpu_usage_percent), 2) AS avg_cpu,
       COUNT(*) AS records_above_threshold
FROM infrastructure_metrics
WHERE cpu_usage_percent > 85
GROUP BY server_id
ORDER BY avg_cpu DESC;

-- 19. Servers exceeding memory threshold (>85%)
SELECT server_id,
       ROUND(AVG(memory_usage_percent), 2) AS avg_mem,
       COUNT(*) AS records_above_threshold
FROM infrastructure_metrics
WHERE memory_usage_percent > 85
GROUP BY server_id
ORDER BY avg_mem DESC;

-- 20. Estimated financial loss by service (INR)
-- Uses pre-computed business_impact table
SELECT service_name, estimated_loss_inr, incident_count, total_downtime_min
FROM business_impact
ORDER BY estimated_loss_inr DESC;

-- 21. Rolling 24-hour average CPU per server (window function)
SELECT timestamp, server_id,
       cpu_usage_percent,
       AVG(cpu_usage_percent) OVER (
           PARTITION BY server_id
           ORDER BY timestamp
           ROWS BETWEEN 23 PRECEDING AND CURRENT ROW
       ) AS rolling_24h_avg_cpu
FROM infrastructure_metrics
ORDER BY server_id, timestamp
LIMIT 1000;

-- 22. Rank servers by total downtime
SELECT server_id,
       SUM(duration_minutes) AS total_downtime,
       RANK() OVER (ORDER BY SUM(duration_minutes) DESC) AS downtime_rank
FROM incidents
GROUP BY server_id;

-- 23. Compare current vs previous month incident count
WITH monthly AS (
    SELECT strftime('%Y-%m', incident_start) AS month,
           COUNT(*) AS incident_count
    FROM incidents
    GROUP BY month
)
SELECT month, incident_count,
       LAG(incident_count) OVER (ORDER BY month) AS prev_month_count,
       incident_count - LAG(incident_count) OVER (ORDER BY month) AS change
FROM monthly;

-- 24. Cumulative downtime per service over time
SELECT service_name,
       DATE(incident_start) AS date,
       SUM(duration_minutes) AS daily_downtime,
       SUM(SUM(duration_minutes)) OVER (
           PARTITION BY service_name
           ORDER BY DATE(incident_start)
       ) AS cumulative_downtime
FROM incidents
GROUP BY service_name, DATE(incident_start)
ORDER BY service_name, date;

-- 25. Services affected by dependency failures
-- Shows services that depend on a given failed service
SELECT sd.service AS affected_service,
       sd.depends_on AS failed_dependency,
       sd.dependency_type
FROM service_dependencies sd
WHERE sd.depends_on IN (
    SELECT DISTINCT service_name FROM incidents
    WHERE severity = 'Critical'
);

-- 26. Hour-over-hour CPU change
SELECT timestamp, server_id, cpu_usage_percent,
       LAG(cpu_usage_percent) OVER (
           PARTITION BY server_id ORDER BY timestamp
       ) AS prev_cpu,
       cpu_usage_percent - LAG(cpu_usage_percent) OVER (
           PARTITION BY server_id ORDER BY timestamp
       ) AS cpu_change
FROM infrastructure_metrics
ORDER BY server_id, timestamp
LIMIT 500;

-- 27. Repeat incidents within 24 hours (same server)
SELECT a.server_id, a.incident_id, a.incident_start,
       b.incident_id AS repeat_incident_id, b.incident_start AS repeat_start
FROM incidents a
JOIN incidents b
  ON a.server_id = b.server_id
  AND b.incident_start > a.incident_start
  AND (julianday(b.incident_start) - julianday(a.incident_start)) * 24 <= 24
  AND a.incident_id <> b.incident_id
ORDER BY a.server_id, a.incident_start;

-- 28. Services violating 99.9% availability SLA
WITH obs AS (SELECT 90 * 24 * 60 AS total_min),
dt  AS (
    SELECT service_name, SUM(duration_minutes) AS downtime_min
    FROM incidents GROUP BY service_name
)
SELECT dt.service_name,
       ROUND((o.total_min - dt.downtime_min) / o.total_min * 100, 4) AS availability_pct
FROM dt, obs o
WHERE (o.total_min - dt.downtime_min) / o.total_min * 100 < 99.9
ORDER BY availability_pct;

-- 29. Percentage contribution to total downtime
SELECT service_name,
       SUM(duration_minutes) AS service_downtime,
       ROUND(SUM(duration_minutes) * 100.0 /
             (SELECT SUM(duration_minutes) FROM incidents), 2) AS pct_of_total
FROM incidents
GROUP BY service_name
ORDER BY pct_of_total DESC;

-- 30. Highest-risk infrastructure components
-- Combines incident frequency, severity and downtime
SELECT i.service_name,
       COUNT(*)                                AS incident_count,
       SUM(CASE WHEN i.severity='Critical' THEN 1 ELSE 0 END) AS critical_count,
       SUM(i.duration_minutes)                 AS total_downtime,
       ROUND(AVG(m.cpu_usage_percent), 2)      AS avg_cpu,
       ROUND(AVG(m.memory_usage_percent), 2)   AS avg_mem,
       DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) AS risk_rank
FROM incidents i
LEFT JOIN infrastructure_metrics m ON i.server_id = m.server_id
GROUP BY i.service_name
ORDER BY risk_rank;
