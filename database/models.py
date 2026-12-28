from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from database.db import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True)
    name = Column(String(80), unique=True, nullable=False)
    patients = relationship("Patient", back_populates="department")
    beds = relationship("Bed", back_populates="department")
    staff = relationship("Staff", back_populates="department")


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True)
    public_id = Column(String(24), unique=True, nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    arrival_time = Column(DateTime, nullable=False)
    waiting_minutes = Column(Integer, default=0, nullable=False)
    priority = Column(String(20), default="Routine", nullable=False)
    status = Column(String(24), default="Waiting", nullable=False)
    department = relationship("Department", back_populates="patients")
    visits = relationship("PatientVisit", back_populates="patient")


class Bed(Base):
    __tablename__ = "beds"

    id = Column(Integer, primary_key=True)
    bed_code = Column(String(24), unique=True, nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    status = Column(String(20), default="Available", nullable=False)
    department = relationship("Department", back_populates="beds")


class Staff(Base):
    __tablename__ = "staff"

    id = Column(Integer, primary_key=True)
    staff_code = Column(String(24), unique=True, nullable=False)
    display_name = Column(String(80), nullable=False)
    designation = Column(String(40), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    availability = Column(String(20), default="Available", nullable=False)
    shift = Column(String(20), nullable=False)
    department = relationship("Department", back_populates="staff")


class PatientVisit(Base):
    __tablename__ = "patient_visits"

    id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    arrival_time = Column(DateTime, nullable=False, index=True)
    discharge_time = Column(DateTime, nullable=True)
    patient = relationship("Patient", back_populates="visits")
    department = relationship("Department")


class BedSnapshot(Base):
    __tablename__ = "bed_status_snapshots"

    id = Column(Integer, primary_key=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    recorded_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    total = Column(Integer, nullable=False)
    occupied = Column(Integer, nullable=False)
    available = Column(Integer, nullable=False)
    reserved = Column(Integer, nullable=False)
    department = relationship("Department")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True)
    title = Column(String(160), nullable=False)
    description = Column(Text, nullable=False)
    department = Column(String(80), default="Hospital-wide", nullable=False)
    severity = Column(String(16), nullable=False)
    generated_by = Column(String(80), nullable=False)
    status = Column(String(20), default="New", nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)


class AgentLog(Base):
    __tablename__ = "agent_logs"

    id = Column(Integer, primary_key=True)
    agent_name = Column(String(100), nullable=False)
    task = Column(String(200), nullable=False)
    status = Column(String(20), nullable=False)
    output_summary = Column(Text, nullable=False)
    executed_at = Column(DateTime, server_default=func.now(), nullable=False)


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True)
    title = Column(String(160), nullable=False)
    problem = Column(Text, nullable=False)
    analysis = Column(Text, nullable=False)
    action = Column(Text, nullable=False)
    expected_benefit = Column(Text, nullable=False)
    priority = Column(String(16), nullable=False)
    status = Column(String(24), default="Pending Review", nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)


class SimulationHistory(Base):
    __tablename__ = "simulation_history"

    id = Column(Integer, primary_key=True)
    scenario = Column(String(100), nullable=False)
    demand_multiplier = Column(Float, nullable=False)
    staff_reduction_pct = Column(Float, nullable=False)
    capacity_reduction_pct = Column(Float, nullable=False)
    active = Column(Boolean, default=True, nullable=False)
    summary = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)


class AppSetting(Base):
    __tablename__ = "app_settings"

    key = Column(String(80), primary_key=True)
    value = Column(String(200), nullable=False)
