"""tests/test_business_impact.py"""
import pytest
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def _sample_incidents():
    return pd.DataFrame({
        "incident_id":    ["INC-001","INC-002"],
        "server_id":      ["SRV-001","SRV-002"],
        "service_name":   ["Payment Service","API Gateway"],
        "incident_start": pd.to_datetime(["2024-01-01","2024-01-02"]),
        "incident_end":   pd.to_datetime(["2024-01-01 02:00","2024-01-02 01:00"]),
        "duration_minutes": [120, 60],
        "severity":       ["Critical","High"],
        "incident_category": ["Hardware Failure","Software Bug"],
        "simulated_root_cause": ["CPU Overload","Memory Leak"],
        "recovery_action": ["Server Restart","Service Restart"],
        "affected_users": [5000, 2000],
        "parent_incident_id": [None, None],
    })


def test_revenue_loss_formula():
    from src.business_impact import revenue_loss
    # Payment Service weight = 0.30, rev=5000, duration=60
    loss = revenue_loss(60, "Payment Service", 5000)
    assert loss == round(60 * 5000 * 0.30, 2)


def test_revenue_loss_zero_duration():
    from src.business_impact import revenue_loss
    assert revenue_loss(0, "Payment Service") == 0.0


def test_service_impact_columns():
    from src.business_impact import compute_service_impact
    inc = _sample_incidents()
    result = compute_service_impact(inc)
    for col in ["service_name","incident_count","total_downtime_min","estimated_loss_inr"]:
        assert col in result.columns


def test_service_impact_positive_loss():
    from src.business_impact import compute_service_impact
    inc = _sample_incidents()
    result = compute_service_impact(inc)
    assert (result["estimated_loss_inr"] >= 0).all()


def test_severity_impact():
    from src.business_impact import compute_severity_impact
    inc = _sample_incidents()
    result = compute_severity_impact(inc)
    assert "severity" in result.columns
    assert len(result) == 2


def test_empty_incidents():
    from src.business_impact import compute_service_impact
    empty = pd.DataFrame(columns=["incident_id","server_id","service_name",
                                   "duration_minutes","severity","affected_users"])
    result = compute_service_impact(empty)
    assert result.empty
