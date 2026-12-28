class OperationsCoordinationAgent:
    name = "Operations Coordination Agent"

    def run(self, data, results):
        successful = [name for name, result in results.items() if result.get("status") == "Completed"]
        failed = [name for name, result in results.items() if result.get("status") != "Completed"]
        flow = results.get("patient_flow", {}).get("data", {})
        beds = results.get("bed_capacity", {}).get("data", {})
        insights = [
            f"{flow.get('waiting_patients', 0)} simulated patients are currently waiting.",
            f"Overall simulated bed occupancy is {beds.get('occupancy_pct', 0)}%.",
        ]
        if failed:
            insights.append("Some agent results are incomplete; review execution status before acting.")
        return {
            "status": "Completed",
            "successful_agents": successful,
            "failed_agents": failed,
            "insights": insights,
            "summary": " | ".join(insights),
            "alerts": [],
        }
