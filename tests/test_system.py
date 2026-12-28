from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from agents.orchestrator import AgentOrchestrator
from database import db, seed_data
from database.models import AgentLog, Alert, Bed, Department, Recommendation, SimulationHistory, Staff


@pytest.fixture
def demo_database(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}", connect_args={"check_same_thread": False})
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    db.Base.metadata.create_all(engine)
    monkeypatch.setattr(seed_data, "SessionLocal", factory)
    monkeypatch.setattr("agents.orchestrator.SessionLocal", factory)
    seed_data.seed_demo_data()
    return factory


def test_seed_is_idempotent(demo_database):
    session = demo_database()
    try:
        original = (session.query(Department).count(), session.query(Bed).count(), session.query(Staff).count())
    finally:
        session.close()
    seed_data.seed_demo_data()
    session = demo_database()
    try:
        assert (session.query(Department).count(), session.query(Bed).count(), session.query(Staff).count()) == original
    finally:
        session.close()


def test_each_agent_returns_data_from_database(demo_database):
    orchestrator = AgentOrchestrator()
    snapshot = orchestrator.snapshot()
    assert orchestrator.patient_flow.run(snapshot)["department_counts"]
    assert orchestrator.bed_capacity.run(snapshot)["total_beds"] > 0
    assert orchestrator.staff_availability.run(snapshot)["available_doctors"] > 0
    forecast = orchestrator.demand_forecasting.run(snapshot)
    assert len(forecast["history"]) == 45
    assert len(forecast["forecast"]) == 7
    partial = {
        "patient_flow": {"status": "Completed", "data": orchestrator.patient_flow.run(snapshot)},
        "bed_capacity": {"status": "Completed", "data": orchestrator.bed_capacity.run(snapshot)},
        "staff_availability": {"status": "Completed", "data": orchestrator.staff_availability.run(snapshot)},
        "demand_forecasting": {"status": "Completed", "data": forecast},
    }
    recommendation = orchestrator.resource_optimization.run(snapshot, partial)
    assert recommendation["recommendations"]
    coordinated = orchestrator.operations_coordination.run(snapshot, partial)
    assert len(coordinated["successful_agents"]) == 4


def test_orchestrator_persists_logs_alerts_and_recommendations(demo_database):
    result = AgentOrchestrator().run_all()
    assert all(result[key]["status"] == "Completed" for key in (
        "patient_flow", "bed_capacity", "staff_availability",
        "demand_forecasting", "resource_optimization", "operations_coordination",
    ))
    session = demo_database()
    try:
        assert session.query(AgentLog).count() == 6
        assert session.query(Alert).count() >= 2
        assert session.query(Recommendation).count() >= 1
    finally:
        session.close()


def test_agent_failure_does_not_stop_remaining_agents(demo_database, monkeypatch):
    orchestrator = AgentOrchestrator()

    def fail(_snapshot):
        raise RuntimeError("intentional test failure")

    monkeypatch.setattr(orchestrator.patient_flow, "run", fail)
    result = orchestrator.run_all()
    assert result["patient_flow"]["status"] == "Error"
    assert result["bed_capacity"]["status"] == "Completed"
    assert result["operations_coordination"]["status"] == "Completed"
    assert "patient_flow" in result["operations_coordination"]["data"]["failed_agents"]


def test_simulation_is_saved_and_overlays_data(demo_database):
    orchestrator = AgentOrchestrator()
    baseline = orchestrator.snapshot()
    before_waiting = sum(patient["status"] == "Waiting" for patient in baseline["patients"])
    before_occupied = sum(bed["status"] == "Occupied" for bed in baseline["beds"])
    result = orchestrator.simulate("Surge demo", 2.0, 40, 35)
    assert result["bed_capacity"]["status"] == "Completed"
    simulated = orchestrator.snapshot()
    assert sum(patient["status"] == "Waiting" for patient in simulated["patients"]) >= before_waiting
    assert sum(bed["status"] == "Occupied" for bed in simulated["beds"]) >= before_occupied
    assert simulated["simulation"]["scenario"] == "Surge demo"
    session = demo_database()
    try:
        assert session.query(SimulationHistory).filter_by(active=True).count() == 1
    finally:
        session.close()
    AgentOrchestrator.deactivate_simulation()
    assert AgentOrchestrator().snapshot()["simulation"]["scenario"] == "Normal conditions"


def test_individual_agent_run_and_data_updates_persist(demo_database):
    orchestrator = AgentOrchestrator()
    result = orchestrator.run_agent("bed_capacity")
    assert result["bed_capacity"]["status"] == "Completed"
    session = demo_database()
    try:
        bed = session.query(Bed).first()
        bed.status = "Reserved"
        session.commit()
        assert session.query(Bed).filter_by(id=bed.id).one().status == "Reserved"
        assert session.query(AgentLog).filter_by(agent_name="Bed Capacity Agent").count() == 1
    finally:
        session.close()


def test_alert_lifecycle_and_csv_export_shape(demo_database):
    session = demo_database()
    try:
        alert = session.query(Alert).first()
        alert.status = "Acknowledged"
        session.commit()
        assert session.query(Alert).filter_by(id=alert.id).one().status == "Acknowledged"
        report = pd.DataFrame([{"Metric": "Demo count", "Value": session.query(Department).count()}])
        csv_text = report.to_csv(index=False)
        assert csv_text.startswith("Metric,Value")
        assert "Demo count" in csv_text
    finally:
        session.close()


def test_all_navigation_routes_are_rendered():
    from streamlit.testing.v1 import AppTest

    application = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=45).run()
    assert not application.exception
    for page in application.radio[0].options:
        application.radio[0].set_value(page).run()
        assert not application.exception, f"Navigation page failed: {page}"
