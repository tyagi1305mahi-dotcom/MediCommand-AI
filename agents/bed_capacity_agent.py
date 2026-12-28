class BedCapacityAgent:
    name = "Bed Capacity Agent"

    def run(self, data):
        beds = data["beds"]
        counts = {status: sum(bed["status"] == status for bed in beds) for status in ("Occupied", "Available", "Reserved")}
        total = len(beds)
        occupancy = round(counts["Occupied"] / total * 100, 1) if total else 0
        departments = {}
        alerts = []
        for name in data["department_names"]:
            subset = [bed for bed in beds if bed["department"] == name]
            occupied = sum(bed["status"] == "Occupied" for bed in subset)
            available = sum(bed["status"] == "Available" for bed in subset)
            rate = round(occupied / len(subset) * 100, 1) if subset else 0
            departments[name] = {"total": len(subset), "occupied": occupied, "available": available, "occupancy_pct": rate}
            if rate >= data["critical_occupancy_threshold"]:
                alerts.append({"title": f"{name} bed capacity critical", "description": f"Simulated bed occupancy is {rate}%.", "department": name, "severity": "Critical"})
            elif rate >= data["warning_occupancy_threshold"]:
                alerts.append({"title": f"{name} bed occupancy elevated", "description": f"Simulated bed occupancy is {rate}%.", "department": name, "severity": "High"})
        return {
            "total_beds": total,
            "occupied_beds": counts["Occupied"],
            "available_beds": counts["Available"],
            "reserved_beds": counts["Reserved"],
            "occupancy_pct": occupancy,
            "departments": departments,
            "alerts": alerts,
            "recommendations": ["Review bed status and capacity across departments; administrator approval is required for operational changes."],
        }
