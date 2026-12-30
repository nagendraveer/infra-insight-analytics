-- advanced_queries.sql – Advanced SQL with CTEs, window functions

-- CTE: Server health tier classification
WITH resource_avg AS (
    SELECT server_id,
           AVG(cpu_usage_percent)    AS avg_cpu,
           AVG(memory_usage_percent) AS avg_mem,
           AVG(disk_usage_percent)   AS avg_disk
    FROM infrastructure_metrics
    GROUP BY server_id
),
health_tier AS (
    SELECT server_id, avg_cpu, avg_mem, avg_disk,
           CASE
               WHEN avg_cpu > 85 OR avg_mem > 85 OR avg_disk > 90 THEN 'Critical'
               WHEN avg_cpu > 75 OR avg_mem > 75 OR avg_disk > 80 THEN 'Warning'
               ELSE 'Healthy'
           END AS health_tier
    FROM resource_avg
)
SELECT h.server_id, h.health_tier,
       ROUND(h.avg_cpu, 2) AS avg_cpu,
       ROUND(h.avg_mem, 2) AS avg_mem,
       COUNT(i.incident_id) AS incident_count
FROM health_tier h
LEFT JOIN incidents i ON h.server_id = i.server_id
GROUP BY h.server_id, h.health_tier, h.avg_cpu, h.avg_mem
ORDER BY h.health_tier, incident_count DESC;

-- Window: Percentile ranking of servers by response time
SELECT server_id,
       ROUND(AVG(response_time_ms), 2) AS avg_response_ms,
       NTILE(4) OVER (ORDER BY AVG(response_time_ms)) AS quartile,
       PERCENT_RANK() OVER (ORDER BY AVG(response_time_ms)) AS pct_rank
FROM infrastructure_metrics
GROUP BY server_id;

-- CTE: Identify cascading incidents (child incidents within 1 hour of parent)
WITH parent_incidents AS (
    SELECT incident_id, server_id, incident_start, service_name
    FROM incidents
    WHERE parent_incident_id IS NULL
),
cascades AS (
    SELECT p.incident_id AS parent_id,
           c.incident_id AS child_id,
           p.service_name AS parent_service,
           c.service_name AS child_service,
           (julianday(c.incident_start) - julianday(p.incident_start)) * 60 AS delay_min
    FROM parent_incidents p
    JOIN incidents c ON c.parent_incident_id = p.incident_id
)
SELECT * FROM cascades ORDER BY delay_min;
