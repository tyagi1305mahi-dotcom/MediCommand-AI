from datetime import datetime, timedelta
import random

from database.db import SessionLocal
from database.models import (
    Alert,
    Bed,
    BedSnapshot,
    Department,
    Patient,
    PatientVisit,
    Staff,
)
from config.settings import DEPARTMENTS


def seed_demo_data():
    session = SessionLocal()
    try:
        if session.query(Department).count():
            if not session.query(BedSnapshot).count():
                for dept in session.query(Department).all():
                    bed_rows = session.query(Bed).filter_by(department_id=dept.id).all()
                    session.add(BedSnapshot(
                        department_id=dept.id,
                        total=len(bed_rows),
                        occupied=sum(bed.status == "Occupied" for bed in bed_rows),
                        available=sum(bed.status == "Available" for bed in bed_rows),
                        reserved=sum(bed.status == "Reserved" for bed in bed_rows),
                    ))
                session.commit()
            return
        rng = random.Random(23)
        departments = [Department(name=name) for name in DEPARTMENTS]
        session.add_all(departments)
        session.flush()
        now = datetime.now().replace(second=0, microsecond=0)

        for dept in departments:
            bed_count = 28 if dept.name == "Emergency" else 22
            for number in range(1, bed_count + 1):
                if number <= int(bed_count * rng.uniform(0.58, 0.84)):
                    status = "Occupied"
                elif number % 13 == 0:
                    status = "Reserved"
                else:
                    status = "Available"
                session.add(Bed(
                    bed_code=f"{dept.name[:3].upper()}-{number:02d}",
                    department_id=dept.id,
                    status=status,
                ))
            for number in range(1, 13):
                designation = "Doctor" if number <= 5 else "Nurse"
                availability = "Available" if number % 5 else "Off duty"
                session.add(Staff(
                    staff_code=f"{dept.name[:3].upper()}-{number:03d}",
                    display_name=f"Demo {designation} {dept.name[:3].upper()}-{number:02d}",
                    designation=designation,
                    department_id=dept.id,
                    availability=availability,
                    shift=("Day", "Evening", "Night")[number % 3],
                ))

        session.flush()
        for dept in departments:
            bed_rows = session.query(Bed).filter_by(department_id=dept.id).all()
            session.add(BedSnapshot(
                department_id=dept.id,
                total=len(bed_rows),
                occupied=sum(bed.status == "Occupied" for bed in bed_rows),
                available=sum(bed.status == "Available" for bed in bed_rows),
                reserved=sum(bed.status == "Reserved" for bed in bed_rows),
            ))

        # Fictional visit history supports the local forecasting model.
        for number in range(1, 421):
            dept = departments[(number * 7 + rng.randrange(len(departments))) % len(departments)]
            arrival = now - timedelta(
                days=rng.randrange(45),
                hours=rng.randrange(24),
                minutes=rng.randrange(60),
            )
            status = rng.choices(
                ["Waiting", "In Progress", "Admitted", "Discharged"],
                weights=[12, 12, 25, 51],
            )[0]
            patient = Patient(
                public_id=f"DEMO-{number:05d}",
                department_id=dept.id,
                arrival_time=arrival,
                waiting_minutes=rng.randint(3, 150),
                priority=rng.choices(
                    ["Routine", "Priority", "Urgent"],
                    weights=[65, 27, 8],
                )[0],
                status=status,
            )
            session.add(patient)
            session.flush()
            discharged_at = arrival + timedelta(hours=rng.randint(1, 18)) if status == "Discharged" else None
            session.add(PatientVisit(
                patient_id=patient.id,
                department_id=dept.id,
                arrival_time=arrival,
                discharge_time=discharged_at,
            ))

        seed_alerts = [
            Alert(
                title="Emergency queue elevated",
                description="The simulated emergency queue is above the routine review threshold.",
                department="Emergency",
                severity="High",
                generated_by="Patient Flow Agent",
            ),
            Alert(
                title="Review capacity distribution",
                description="A routine operational review of bed and staff distribution is recommended.",
                department="Hospital-wide",
                severity="Medium",
                generated_by="Operations Coordination Agent",
            ),
        ]
        session.add_all(seed_alerts)
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
