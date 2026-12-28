class StaffAvailabilityAgent:
    name = "Staff Availability Agent"

    def run(self, data):
        totals = {"Doctor": 0, "Nurse": 0}
        available = {"Doctor": 0, "Nurse": 0}
        departments = {}
        for person in data["staff"]:
            designation = person["designation"]
            totals[designation] = totals.get(designation, 0) + 1
            if person["availability"] == "Available":
                available[designation] = available.get(designation, 0) + 1
            row = departments.setdefault(person["department"], {"total": 0, "available": 0, "doctors": 0, "nurses": 0})
            row["total"] += 1
            row["available"] += person["availability"] == "Available"
            row["doctors"] += designation == "Doctor"
            row["nurses"] += designation == "Nurse"
        shortages = [name for name, row in departments.items() if row["total"] and row["available"] / row["total"] < 0.45]
        recommendations = [
            f"Administrator review recommended for simulated availability in {name}; this agent does not assign clinical duties."
            for name in shortages
        ]
        alerts = [{
            "title": f"Staff availability review: {name}",
            "description": f"{departments[name]['available']} of {departments[name]['total']} demo staff marked available.",
            "department": name,
            "severity": "High",
        } for name in shortages]
        return {
            "total_doctors": totals.get("Doctor", 0),
            "available_doctors": available.get("Doctor", 0),
            "total_nurses": totals.get("Nurse", 0),
            "available_nurses": available.get("Nurse", 0),
            "departments": departments,
            "shortage_departments": shortages,
            "recommendations": recommendations or ["No simulated department currently meets the staff shortage rule."],
            "alerts": alerts,
        }
