from datetime import datetime
import json

from agents.bed_capacity_agent import BedCapacityAgent
from agents.demand_forecasting_agent import DemandForecastingAgent
from agents.operations_coordination_agent import OperationsCoordinationAgent
from agents.patient_flow_agent import PatientFlowAgent
from agents.resource_optimization_agent import ResourceOptimizationAgent
from agents.staff_availability_agent import StaffAvailabilityAgent
from config.settings import DEFAULT_OCCUPANCY_CRITICAL, DEFAULT_OCCUPANCY_WARNING
from database.db import SessionLocal
from database.models import (
    AgentLog,
    Alert,
    AppSetting,
    Bed,
    Department,
    Patient,
    PatientVisit,
    Recommendation,
    SimulationHistory,
    Staff,
)


class AgentOrchestrator:
    """Runs independent operational agents and persists their results."""

    def __init__(self):
        self.patient_flow = PatientFlowAgent()
        self.bed_capacity = BedCapacityAgent()
        self.staff_availability = StaffAvailabilityAgent()
        self.demand_forecasting = DemandForecastingAgent()
        self.resource_optimization = ResourceOptimizationAgent()
        self.operations_coordination = OperationsCoordinationAgent()

    @staticmethod
    def _setting(session, key, fallback):
        row = session.get(AppSetting, key)
        try:
            return float(row.value) if row else fallback
        except (TypeError, ValueError):
            return fallback

    def snapshot(self, include_simulation=True):
        session = SessionLocal()
        try:
            departments = session.query(Department).order_by(Department.name).all()
            patients = session.query(Patient).all()
            beds = session.query(Bed).all()
            staff = session.query(Staff).all()
            visits = session.query(PatientVisit).all()
            simulation = session.query(SimulationHistory).filter_by(active=True).order_by(SimulationHistory.id.desc()).first() if include_simulation else None
            sim = {
                "demand_multiplier": simulation.demand_multiplier if simulation else 1.0,
                "staff_reduction_pct": simulation.staff_reduction_pct if simulation else 0.0,
                "capacity_reduction_pct": simulation.capacity_reduction_pct if simulation else 0.0,
                "scenario": simulation.scenario if simulation else "Normal conditions",
            }
            patient_rows = [{
                "public_id": row.public_id,
                "department": row.department.name,
                "arrival_time": row.arrival_time,
                "waiting_minutes": row.waiting_minutes,
                "priority": row.priority,
                "status": row.status,
            } for row in patients]
            bed_rows = [{
                "bed_code": row.bed_code,
                "department": row.department.name,
                "status": row.status,
            } for row in beds]
            staff_rows = [{
                "staff_code": row.staff_code,
                "display_name": row.display_name,
                "designation": row.designation,
                "department": row.department.name,
                "availability": row.availability,
                "shift": row.shift,
            } for row in staff]
            extra_patients = 0
            if sim["demand_multiplier"] > 1:
                waiting_rows = [p for p in patient_rows if p["status"] == "Waiting"]
                extra_patients = int(len(waiting_rows) * (sim["demand_multiplier"] - 1))
                for index in range(extra_patients):
                    template = waiting_rows[index % len(waiting_rows)] if waiting_rows else None
                    if template:
                        added = dict(template)
                        added["public_id"] = f"SIM-{index + 1:04d}"
                        added["waiting_minutes"] = int(added["waiting_minutes"] * sim["demand_multiplier"])
                        patient_rows.append(added)
            if sim["capacity_reduction_pct"] > 0:
                candidates = [b for b in bed_rows if b["status"] == "Available"]
                for bed in candidates[:int(len(candidates) * sim["capacity_reduction_pct"] / 100)]:
                    bed["status"] = "Reserved"
            if extra_patients:
                available_beds = [bed for bed in bed_rows if bed["status"] == "Available"]
                for bed in available_beds[:min(len(available_beds), extra_patients // 3)]:
                    bed["status"] = "Occupied"
            if sim["staff_reduction_pct"] > 0:
                available_people = [p for p in staff_rows if p["availability"] == "Available"]
                for person in available_people[:int(len(available_people) * sim["staff_reduction_pct"] / 100)]:
                    person["availability"] = "Off duty"
            return {
                "now": datetime.now(),
                "department_names": [dept.name for dept in departments],
                "patients": patient_rows,
                "beds": bed_rows,
                "staff": staff_rows,
                "visits": [{
                    "arrival_time": row.arrival_time,
                    "department": row.department.name,
                } for row in visits],
                "simulation": sim,
                "warning_occupancy_threshold": self._setting(session, "occupancy_warning", DEFAULT_OCCUPANCY_WARNING),
                "critical_occupancy_threshold": self._setting(session, "occupancy_critical", DEFAULT_OCCUPANCY_CRITICAL),
            }
        finally:
            session.close()

    @staticmethod
    def _summary(output):
        if "recommendations" in output:
            items = output["recommendations"][:2]
            summaries = [item.get("title", "Recommendation") if isinstance(item, dict) else str(item) for item in items]
            return "; ".join(summaries)[:500]
        if "findings" in output:
            return "; ".join(output["findings"][:3])[:500]
        return json.dumps(output, default=str)[:500]

    def run_all(self):
        session = SessionLocal()
        try:
            snapshot = self.snapshot()
            tasks = (
                ("patient_flow", self.patient_flow, lambda: self.patient_flow.run(snapshot), "Monitor queues and wait times"),
                ("bed_capacity", self.bed_capacity, lambda: self.bed_capacity.run(snapshot), "Review bed capacity and occupancy"),
                ("staff_availability", self.staff_availability, lambda: self.staff_availability.run(snapshot), "Review demo staff availability"),
                ("demand_forecasting", self.demand_forecasting, lambda: self.demand_forecasting.run(snapshot), "Forecast near-term simulated demand"),
            )
            results = {}
            for key, agent, execute, task in tasks:
                try:
                    output = execute()
                    results[key] = {"status": "Completed", "data": output}
                    session.add(AgentLog(agent_name=agent.name, task=task, status="Completed", output_summary=self._summary(output)))
                    for alert in output.get("alerts", []):
                        self._save_alert(session, alert, agent.name)
                except Exception as exc:
                    results[key] = {"status": "Error", "error": str(exc), "data": {}}
                    session.add(AgentLog(agent_name=agent.name, task=task, status="Error", output_summary=str(exc)[:500]))

            try:
                output = self.resource_optimization.run(snapshot, results)
                results["resource_optimization"] = {"status": "Completed", "data": output}
                session.add(AgentLog(agent_name=self.resource_optimization.name, task="Combine flow, capacity, staff, and forecast findings", status="Completed", output_summary=self._summary(output)))
                for recommendation in output["recommendations"]:
                    exists = session.query(Recommendation).filter_by(
                        title=recommendation["title"], status="Pending Review"
                    ).first()
                    if not exists:
                        session.add(Recommendation(**recommendation))
            except Exception as exc:
                results["resource_optimization"] = {"status": "Error", "error": str(exc), "data": {}}
                session.add(AgentLog(agent_name=self.resource_optimization.name, task="Combine operational findings", status="Error", output_summary=str(exc)[:500]))

            try:
                coordination = self.operations_coordination.run(snapshot, results)
                results["operations_coordination"] = {"status": "Completed", "data": coordination}
                session.add(AgentLog(agent_name=self.operations_coordination.name, task="Consolidate agent findings and prioritize issues", status="Completed", output_summary=coordination["summary"]))
            except Exception as exc:
                results["operations_coordination"] = {"status": "Error", "error": str(exc), "data": {}}
                session.add(AgentLog(agent_name=self.operations_coordination.name, task="Consolidate operational findings", status="Error", output_summary=str(exc)[:500]))

            session.commit()
            results["executed_at"] = datetime.now().isoformat(timespec="seconds")
            return results
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    @staticmethod
    def _save_alert(session, item, agent_name):
        active = session.query(Alert).filter(
            Alert.title == item["title"],
            Alert.department == item.get("department", "Hospital-wide"),
            Alert.status != "Resolved",
        ).first()
        if active:
            active.description = item["description"]
            active.severity = item["severity"]
            return
        session.add(Alert(
            title=item["title"],
            description=item["description"],
            department=item.get("department", "Hospital-wide"),
            severity=item["severity"],
            generated_by=agent_name,
        ))

    def run_agent(self, key):
        mapping = {
            "patient_flow": self.patient_flow,
            "bed_capacity": self.bed_capacity,
            "staff_availability": self.staff_availability,
            "demand_forecasting": self.demand_forecasting,
        }
        if key not in mapping:
            return self.run_all()
        session = SessionLocal()
        agent = mapping[key]
        task = f"Focused run: {agent.name}"
        try:
            snapshot = self.snapshot()
            output = agent.run(snapshot)
            session.add(AgentLog(
                agent_name=agent.name,
                task=task,
                status="Completed",
                output_summary=self._summary(output),
            ))
            for alert in output.get("alerts", []):
                self._save_alert(session, alert, agent.name)
            session.commit()
            return {key: {"status": "Completed", "data": output}, "executed_at": datetime.now().isoformat(timespec="seconds")}
        except Exception as exc:
            session.rollback()
            session.add(AgentLog(agent_name=agent.name, task=task, status="Error", output_summary=str(exc)[:500]))
            session.commit()
            return {key: {"status": "Error", "error": str(exc), "data": {}}, "executed_at": datetime.now().isoformat(timespec="seconds")}
        finally:
            session.close()

    def simulate(self, scenario, demand_multiplier, staff_reduction_pct, capacity_reduction_pct):
        session = SessionLocal()
        try:
            session.query(SimulationHistory).filter_by(active=True).update({"active": False})
            run = SimulationHistory(
                scenario=scenario,
                demand_multiplier=demand_multiplier,
                staff_reduction_pct=staff_reduction_pct,
                capacity_reduction_pct=capacity_reduction_pct,
                active=True,
                summary="Simulation parameters saved. Operational data remains fictional and the run is reversible.",
            )
            session.add(run)
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
        return self.run_all()

    @staticmethod
    def deactivate_simulation():
        session = SessionLocal()
        try:
            session.query(SimulationHistory).filter_by(active=True).update({"active": False})
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
