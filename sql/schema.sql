-- schema.sql
-- InfraInsight MySQL Database Schema
-- Database: infrasight_db

CREATE DATABASE IF NOT EXISTS infrasight_db;
USE infrasight_db;

CREATE TABLE IF NOT EXISTS servers (
    server_id        VARCHAR(20)  PRIMARY KEY,
    server_name      VARCHAR(100) NOT NULL,
    service_name     VARCHAR(100),
    environment      VARCHAR(50),
    region           VARCHAR(50),
    operating_system VARCHAR(100),
    criticality_level VARCHAR(20),
    hourly_cost_inr  DECIMAL(10,2),
    INDEX idx_service (service_name),
    INDEX idx_env     (environment)
);

CREATE TABLE IF NOT EXISTS incidents (
    incident_id        VARCHAR(20)  PRIMARY KEY,
    server_id          VARCHAR(20),
    service_name       VARCHAR(100),
    incident_start     DATETIME,
    incident_end       DATETIME,
    duration_minutes   INT,
    severity           VARCHAR(20),
    incident_category  VARCHAR(100),
    simulated_root_cause VARCHAR(100),
    recovery_action    VARCHAR(100),
    affected_users     INT,
    parent_incident_id VARCHAR(20),
    FOREIGN KEY (server_id) REFERENCES servers(server_id),
    INDEX idx_severity (severity),
    INDEX idx_service  (service_name),
    INDEX idx_start    (incident_start)
);

CREATE TABLE IF NOT EXISTS infrastructure_metrics (
    id                  BIGINT AUTO_INCREMENT PRIMARY KEY,
    timestamp           DATETIME,
    server_id           VARCHAR(20),
    service_name        VARCHAR(100),
    environment         VARCHAR(50),
    cpu_usage_percent   DECIMAL(6,2),
    memory_usage_percent DECIMAL(6,2),
    disk_usage_percent  DECIMAL(6,2),
    network_latency_ms  DECIMAL(10,2),
    response_time_ms    DECIMAL(10,2),
    error_rate_percent  DECIMAL(6,3),
    server_status       VARCHAR(20),
    incident_status     VARCHAR(20),
    FOREIGN KEY (server_id) REFERENCES servers(server_id),
    INDEX idx_ts        (timestamp),
    INDEX idx_server    (server_id),
    INDEX idx_status    (server_status)
);

CREATE TABLE IF NOT EXISTS service_dependencies (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    service         VARCHAR(100) NOT NULL,
    depends_on      VARCHAR(100) NOT NULL,
    dependency_type VARCHAR(20),
    UNIQUE KEY uq_dep (service, depends_on)
);

CREATE TABLE IF NOT EXISTS anomaly_results (
    id              BIGINT AUTO_INCREMENT PRIMARY KEY,
    timestamp       DATETIME,
    server_id       VARCHAR(20),
    service_name    VARCHAR(100),
    if_anomaly      TINYINT,
    zscore_anomaly  TINYINT,
    iqr_anomaly     TINYINT,
    ensemble_anomaly TINYINT,
    if_score        DECIMAL(8,4),
    INDEX idx_ts    (timestamp),
    INDEX idx_ens   (ensemble_anomaly)
);

CREATE TABLE IF NOT EXISTS business_impact (
    service_name        VARCHAR(100) PRIMARY KEY,
    incident_count      INT,
    total_downtime_min  DECIMAL(12,2),
    estimated_loss_inr  DECIMAL(15,2),
    avg_affected_users  DECIMAL(10,0)
);
