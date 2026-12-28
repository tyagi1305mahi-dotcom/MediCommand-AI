from collections import defaultdict
from statistics import mean


class PatientFlowAgent:
    name = "Patient Flow Monitoring Agent"

    def run(self, data):
        counts = defaultdict(int)
        waits = defaultdict(list)
        waiting = 0
        active_patients = [patient for patient in data["patients"] if patient["status"] in ("Waiting", "In Progress", "Admitted")]
        for patient in active_patients:
            counts[patient["department"]] += 1
            waits[patient["department"]].append(patient["waiting_minutes"])
            waiting += patient["status"] == "Waiting"
        departments = {
            name: {
                "patients": count,
                "average_wait_minutes": round(mean(waits[name]), 1) if waits[name] else 0,
                "congestion": "High" if count >= 12 else "Moderate" if count >= 6 else "Normal",
            }
            for name, count in counts.items()
        }
        max_wait_dept = max(departments, key=lambda name: departments[name]["average_wait_minutes"]) if departments else "None"
        alerts = []
        for name, stats in departments.items():
            if stats["patients"] >= 12 or stats["average_wait_minutes"] >= 60:
                alerts.append({
                    "title": f"{name} patient flow requires review",
                    "description": f"{stats['patients']} active simulated patients; average wait {stats['average_wait_minutes']} minutes.",
                    "department": name,
                    "severity": "High" if stats["average_wait_minutes"] >= 90 else "Medium",
                })
        return {
            "department_counts": dict(counts),
            "departments": departments,
            "waiting_patients": int(waiting),
            "average_wait_minutes": round(mean(p["waiting_minutes"] for p in active_patients), 1) if active_patients else 0,
            "bottleneck_department": max_wait_dept,
            "recommendations": [f"Review patient flow and operational arrangements in {max_wait_dept}."],
            "alerts": alerts,
        }
