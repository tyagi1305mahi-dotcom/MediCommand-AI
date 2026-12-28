class ResourceOptimizationAgent:
    name = "Resource Optimization Agent"

    def run(self, data, results):
        flow = results.get("patient_flow", {}).get("data", {})
        beds = results.get("bed_capacity", {}).get("data", {})
        staff = results.get("staff_availability", {}).get("data", {})
        recs = []
        bottleneck = flow.get("bottleneck_department", "Emergency")
        if flow.get("waiting_patients", 0) >= 12 or flow.get("average_wait_minutes", 0) >= 45:
            recs.append({
                "title": f"Review patient flow in {bottleneck}",
                "problem": f"{flow.get('waiting_patients', 0)} simulated patients are waiting; average wait is {flow.get('average_wait_minutes', 0)} minutes.",
                "analysis": "Queue and wait estimates indicate possible operational pressure; they do not represent clinical urgency.",
                "action": f"Hospital administrators should review available staffing and operational capacity in {bottleneck}.",
                "expected_benefit": "Improved operational coordination and potentially reduced waiting times.",
                "priority": "High",
            })
        if beds.get("occupancy_pct", 0) >= data["warning_occupancy_threshold"]:
            recs.append({
                "title": "Review hospital bed capacity",
                "problem": f"Simulated bed occupancy is {beds.get('occupancy_pct', 0)}%.",
                "analysis": "High occupancy may leave less operational flexibility.",
                "action": "Review bed status and available capacity across departments; no beds are assigned automatically.",
                "expected_benefit": "Clearer visibility into operational capacity.",
                "priority": "High" if beds.get("occupancy_pct", 0) >= data["critical_occupancy_threshold"] else "Medium",
            })
        if staff.get("shortage_departments"):
            names = ", ".join(staff["shortage_departments"])
            recs.append({
                "title": "Administrator review of staff availability",
                "problem": f"Simulated availability is comparatively low in: {names}.",
                "analysis": "The demo staff roster shows a low available share in one or more departments.",
                "action": "An authorized administrator should review staffing levels and arrangements. This agent never assigns clinical duties.",
                "expected_benefit": "Better-informed staffing review while keeping decisions under human control.",
                "priority": "Medium",
            })
        if not recs:
            recs.append({
                "title": "Routine operational review",
                "problem": "No configured high-pressure rule was triggered by the current simulated snapshot.",
                "analysis": "Current values are within prototype thresholds; this is not a guarantee of safe or adequate capacity.",
                "action": "Continue routine administrative monitoring and verify all information against local operations.",
                "expected_benefit": "Maintains visibility without automated operational changes.",
                "priority": "Low",
            })
        return {"recommendations": recs, "alerts": [], "findings": [item["title"] for item in recs]}
