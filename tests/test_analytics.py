"""tests/test_analytics.py"""
import pytest
import pandas as pd
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def _sample_incidents():
    return pd.DataFrame({
        "incident_id":    ["INC-001","INC-002","INC-003"],
        "server_id":      ["SRV-001","SRV-001","SRV-002"],
        "service_name":   ["API Gateway","API Gateway","Payment Service"],
        "incident_start": pd.to_datetime(["2024-01-01 10:00",
                                          "2024-01-01 10:30",
                                          "2024-01-02 08:00"]),
        "incident_end":   pd.to_datetime(["2024-01-01 11:00",
                                          "2024-01-01 12:00",
                                          "2024-01-02 09:30"]),
        "duration_minutes": [60, 90, 90],
        "severity":       ["Critical","High","Medium"],
        "incident_category": ["Hardware Failure","Software Bug","Network Issue"],
        "simulated_root_cause": ["CPU Overload","Memory Leak","Network Congestion"],
        "recovery_action": ["Server Restart","Service Restart","Manual Intervention"],
        "affected_users": [1000, 500, 200],
        "parent_incident_id": [None, "INC-001", None],
    })


def test_availability_formula():
    from src.downtime_analysis import availability
    assert availability(1000, 0)   == 100.0
    assert availability(1000, 100) == 90.0
    assert availability(0, 0)      == 100.0


def test_mttr_calculation():
    from src.downtime_analysis import mttr
    inc = _sample_incidents()
    result = mttr(inc)
    assert result == 80.0  # (60+90+90)/3


def test_mtbf_calculation():
    from src.downtime_analysis import mtbf
    inc = _sample_incidents()
    obs = 90 * 24 * 60
    result = mtbf(inc, obs)
    assert result == round(obs / 3, 2)


def test_mtbf_zero_failures():
    from src.downtime_analysis import mtbf
    empty = pd.DataFrame(columns=["incident_id"])
    result = mtbf(empty, 1000)
    assert result == float("inf")


def test_overlapping_downtime():
    from src.downtime_analysis import total_downtime_minutes, merge_overlapping
    # INC-001: 10:00-11:00, INC-002: 10:30-12:00 → merged: 10:00-12:00 = 120 min
    inc = _sample_incidents()[_sample_incidents()["server_id"] == "SRV-001"]
    result = total_downtime_minutes(inc, "SRV-001")
    assert result == 120.0  # overlapping intervals merged


def test_sla_compliance():
    from src.downtime_analysis import sla_compliance
    r = sla_compliance(99.95, 99.9)
    assert r["compliant"] is True
    r2 = sla_compliance(99.5, 99.9)
    assert r2["compliant"] is False


def test_server_reliability_summary():
    from src.downtime_analysis import server_reliability_summary
    inc = _sample_incidents()
    result = server_reliability_summary(inc)
    assert "availability_pct" in result.columns
    assert (result["availability_pct"] <= 100).all()
    assert (result["availability_pct"] >= 0).all()
