-- views.sql – Reusable SQL views for InfraInsight

-- View: Server availability summary
CREATE VIEW IF NOT EXISTS v_server_availability AS
WITH obs AS (SELECT 90 * 24 * 60 AS total_min),
dt AS (
    SELECT server_id, SUM(duration_minutes) AS downtime_min
    FROM incidents GROUP BY server_id
)
SELECT d.server_id,
       ROUND((o.total_min - d.downtime_min) / o.total_min * 100, 4) AS availability_pct,
       d.downtime_min
FROM dt d, obs o;

-- View: Service incident summary
CREATE VIEW IF NOT EXISTS v_service_incidents AS
SELECT service_name,
       COUNT(*)                                AS total_incidents,
       SUM(CASE WHEN severity='Critical' THEN 1 ELSE 0 END) AS critical,
       SUM(CASE WHEN severity='High'     THEN 1 ELSE 0 END) AS high,
       ROUND(AVG(duration_minutes), 2)         AS avg_duration_min,
       SUM(duration_minutes)                   AS total_downtime_min
FROM incidents
GROUP BY service_name;

-- View: Resource utilisation summary
CREATE VIEW IF NOT EXISTS v_resource_summary AS
SELECT server_id,
       ROUND(AVG(cpu_usage_percent),    2) AS avg_cpu,
       ROUND(AVG(memory_usage_percent), 2) AS avg_mem,
       ROUND(AVG(disk_usage_percent),   2) AS avg_disk,
       ROUND(AVG(network_latency_ms),   2) AS avg_latency,
       ROUND(AVG(error_rate_percent),   3) AS avg_error_rate
FROM infrastructure_metrics
GROUP BY server_id;
