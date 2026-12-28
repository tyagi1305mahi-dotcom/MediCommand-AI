from datetime import datetime
from html import escape
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from agents.orchestrator import AgentOrchestrator
from config.settings import APP_NAME, DEPARTMENTS, TAGLINE
from database.db import SessionLocal, init_db
from database.models import (
    AgentLog,
    Alert,
    AppSetting,
    Bed,
    BedSnapshot,
    Department,
    Patient,
    PatientVisit,
    Recommendation,
    SimulationHistory,
    Staff,
)
from database.seed_data import seed_demo_data


NAV_ITEMS = [
    "Command Center",
    "Patient Flow",
    "Bed Management",
    "Staff Management",
    "Demand Forecasting",
    "Resource Optimization",
    "Emergency Simulation",
    "AI Agent Center",
    "Alerts & Notifications",
    "Reports & Analytics",
    "Settings",
]

AGENT_META = {
    "patient_flow": ("Patient Flow Monitoring Agent", "Monitors queues, waits, arrivals, congestion, and operational bottlenecks."),
    "bed_capacity": ("Bed Capacity Agent", "Tracks occupied, available, and reserved simulated beds."),
    "staff_availability": ("Staff Availability Agent", "Reviews demo staffing and availability; does not assign clinical duties."),
    "demand_forecasting": ("Demand Forecasting Agent", "Uses a local scikit-learn model to estimate upcoming simulated demand."),
    "resource_optimization": ("Resource Optimization Agent", "Creates explainable operational recommendations for administrator review."),
    "operations_coordination": ("Operations Coordination Agent", "Combines agent findings, identifies incomplete results, and prioritizes insights."),
}


def _session():
    return SessionLocal()


def _df(rows):
    return pd.DataFrame(rows)


def _set_agent_results(results):
    st.session_state["agent_results"] = results
    st.session_state["agent_last_run"] = results.get("executed_at", datetime.now().isoformat(timespec="seconds"))


def _run_agents():
    try:
        with st.spinner("Agents are reviewing the latest simulated hospital data..."):
            _set_agent_results(AgentOrchestrator().run_all())
        st.toast("Agent execution completed. Review statuses for any partial failures.")
    except Exception as exc:
        st.error(f"Could not run the agent orchestrator: {exc}")


def _agent_data(key):
    result = st.session_state.get("agent_results", {}).get(key, {})
    return result.get("data", {}) if result else {}


def _agent_findings(payload):
    findings = payload.get("findings") or payload.get("insights") or payload.get("recommendations") or []
    if findings:
        first = findings[0]
        if isinstance(first, dict):
            return first.get("title", "Operational recommendation")
        return str(first)
    if payload.get("department_counts"):
        return f"Monitoring {len(payload['department_counts'])} departments."
    return "Awaiting first execution."


def _hero(title, subtitle=None):
    st.markdown(
        f'<div class="hero"><h1>{title}</h1><p>{subtitle or TAGLINE}</p></div>',
        unsafe_allow_html=True,
    )


def _safety_notice():
    st.markdown(
        '<div class="safety"><strong>Academic demonstration only.</strong> MEDICOMMAND AI does not provide medical advice or clinical decision-making. All data is fictional and simulated. Recommendations require administrator review.</div>',
        unsafe_allow_html=True,
    )


def _kpi(label, value, note, icon):
    st.markdown(
        f'<div class="kpi"><div class="kpi-label">{icon} &nbsp; {label}</div>'
        f'<div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>',
        unsafe_allow_html=True,
    )


def _layout():
    css = Path(__file__).parent / "assets" / "style.css"
    st.markdown(css.read_text(encoding="utf-8"), unsafe_allow_html=True)
    with st.sidebar:
        st.markdown("## 🏥 MEDICOMMAND AI")
        st.caption("HOSPITAL OPERATIONS INTELLIGENCE")
        page = st.radio("COMMAND MENU", NAV_ITEMS, label_visibility="collapsed")
        st.divider()
        if st.button("▶ RUN ALL AI AGENTS", type="primary", use_container_width=True):
            _run_agents()
        st.caption(f"Last execution: {st.session_state.get('agent_last_run', 'Not run yet')}")
        st.divider()
        st.caption("Demo environment · Fictional operational data only")
    return page


def _db_counts():
    snapshot = AgentOrchestrator().snapshot()
    current_patients = [patient for patient in snapshot["patients"] if patient["status"] in ("Waiting", "In Progress", "Admitted")]
    beds = snapshot["beds"]
    staff = snapshot["staff"]
    occupied = sum(bed["status"] == "Occupied" for bed in beds)
    total_beds = len(beds)
    return {
        "patients": len(current_patients),
        "waiting": sum(patient["status"] == "Waiting" for patient in current_patients),
        "occupied": occupied,
        "available_beds": sum(bed["status"] == "Available" for bed in beds),
        "reserved": sum(bed["status"] == "Reserved" for bed in beds),
        "total_beds": total_beds,
        "occupancy": round(occupied / total_beds * 100, 1) if total_beds else 0,
        "doctors": sum(person["designation"] == "Doctor" and person["availability"] == "Available" for person in staff),
        "nurses": sum(person["designation"] == "Nurse" and person["availability"] == "Available" for person in staff),
        "wait": round(sum(patient["waiting_minutes"] for patient in current_patients) / len(current_patients), 1) if current_patients else 0,
    }


def _command_center():
    _hero("Hospital Command Center", "A live operational overview powered by simulated data and coordinated AI agents.")
    _safety_notice()
    if st.button("↻ Refresh operational analysis", key="dashboard_run"):
        _run_agents()
    data = _db_counts()
    cols = st.columns(4)
    metrics = [
        ("Total Patients", data["patients"], "Active demo patient records", "👥"),
        ("Patients Waiting", data["waiting"], "In simulated waiting status", "⏱️"),
        ("Available Beds", data["available_beds"], f"of {data['total_beds']} total", "🛏️"),
        ("Occupied Beds", data["occupied"], f"{data['occupancy']}% occupancy", "🏥"),
        ("Available Doctors", data["doctors"], "Demo roster availability", "🩺"),
        ("Available Nurses", data["nurses"], "Demo roster availability", "👩‍⚕️"),
        ("Average Wait", f"{data['wait']} min", "Active simulated records", "⌛"),
        ("Occupancy Rate", f"{data['occupancy']}%", f"{data['reserved']} reserved beds", "📊"),
    ]
    for index, (label, value, note, icon) in enumerate(metrics):
        with cols[index % 4]:
            _kpi(label, value, note, icon)
    st.write("")
    left, right = st.columns([1.25, 1])
    with left:
        st.markdown("### Patient flow by department")
        flow = _agent_data("patient_flow").get("department_counts", {})
        if flow:
            frame = pd.DataFrame([{"Department": name, "Patients": count} for name, count in flow.items()])
            st.plotly_chart(px.bar(frame, x="Department", y="Patients", color="Patients", color_continuous_scale=["#9bd8e8", "#1684c7"]), use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Run the agents to generate the department flow analysis.")
    with right:
        st.markdown("### Bed occupancy overview")
        fig = go.Figure(data=[go.Pie(labels=["Occupied", "Available", "Reserved"], values=[data["occupied"], data["available_beds"], data["reserved"]], hole=.62, marker_colors=["#2674d9", "#25b88a", "#f0b548"])])
        fig.update_layout(height=310, margin=dict(l=5, r=5, t=5, b=5), legend=dict(orientation="h", y=-.12))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    st.markdown("### Department workload")
    dept_work = _agent_data("patient_flow").get("departments", {})
    if dept_work:
        frame = pd.DataFrame([{"Department": name, **stats} for name, stats in dept_work.items()])
        st.dataframe(frame, hide_index=True, use_container_width=True)
    st.markdown("### Admission and discharge trends")
    session = _session()
    try:
        recent_visits = session.query(PatientVisit).all()
        trend_rows = [{
            "Arrival": row.arrival_time.date(),
            "Discharge": row.discharge_time.date() if row.discharge_time else None,
        } for row in recent_visits]
    finally:
        session.close()
    if trend_rows:
        trend_frame = pd.DataFrame(trend_rows)
        trend_frame["Arrival"] = pd.to_datetime(trend_frame["Arrival"])
        arrival_counts = trend_frame.groupby("Arrival").size().reset_index(name="Admissions")
        discharge_counts = trend_frame.dropna(subset=["Discharge"]).groupby("Discharge").size().reset_index(name="Discharges")
        trend_left, trend_right = st.columns(2)
        with trend_left:
            st.plotly_chart(px.line(arrival_counts, x="Arrival", y="Admissions", markers=True, color_discrete_sequence=["#287bd0"]), use_container_width=True)
        with trend_right:
            if not discharge_counts.empty:
                st.plotly_chart(px.line(discharge_counts, x="Discharge", y="Discharges", markers=True, color_discrete_sequence=["#19a984"]), use_container_width=True)
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### Live operational alerts")
        _show_alerts(limit=5)
    with col2:
        st.markdown("### AI insights")
        insights = _agent_data("operations_coordination").get("insights", [])
        if insights:
            for insight in insights:
                st.info(insight)
        else:
            st.caption("Run all AI agents to generate consolidated insights.")


def _patient_flow():
    _hero("Patient Flow", "Explore fictional patient queues, arrival patterns, and operational wait estimates.")
    _safety_notice()
    session = _session()
    try:
        rows = session.query(Patient).order_by(Patient.arrival_time.desc()).all()
        records = [{
            "Patient ID": row.public_id,
            "Department": row.department.name,
            "Arrival Time": row.arrival_time.strftime("%Y-%m-%d %H:%M"),
            "Waiting Time (min)": row.waiting_minutes,
            "Priority Category": row.priority,
            "Current Status": row.status,
        } for row in rows]
    finally:
        session.close()
    frame = _df(records)
    current = frame[frame["Current Status"].isin(["Waiting", "In Progress", "Admitted"])] if not frame.empty else frame
    avg = current["Waiting Time (min)"].mean() if not current.empty else 0
    a, b, c = st.columns(3)
    a.metric("Active patient records", len(current))
    b.metric("Waiting now", int((current["Current Status"] == "Waiting").sum()) if not current.empty else 0)
    c.metric("Mean wait", f"{avg:.1f} min")
    search_col, dept_col, status_col = st.columns([1.3, 1, 1])
    search = search_col.text_input("Search fictional patient ID", placeholder="DEMO-00001")
    department = dept_col.selectbox("Department", ["All"] + list(DEPARTMENTS))
    status = status_col.selectbox("Status", ["All", "Waiting", "In Progress", "Admitted", "Discharged"])
    filtered = frame
    if search:
        filtered = filtered[filtered["Patient ID"].str.contains(search, case=False, na=False)]
    if department != "All":
        filtered = filtered[filtered["Department"] == department]
    if status != "All":
        filtered = filtered[filtered["Current Status"] == status]
    st.caption(f"{len(filtered)} fictional records match the selected filters.")
    st.dataframe(filtered, use_container_width=True, hide_index=True)
    flow = _agent_data("patient_flow")
    if flow:
        st.subheader("Queue congestion by department")
        dept_frame = pd.DataFrame([{"Department": name, **stats} for name, stats in flow.get("departments", {}).items()])
        if not dept_frame.empty:
            st.plotly_chart(px.bar(dept_frame, x="Department", y="average_wait_minutes", color="congestion", labels={"average_wait_minutes": "Average wait (min)"}, color_discrete_map={"High": "#ef4444", "Moderate": "#f59e0b", "Normal": "#10b981"}), use_container_width=True)


def _bed_management():
    _hero("Bed Management", "Database-backed bed inventory with administrator-controlled demo status updates.")
    _safety_notice()
    session = _session()
    try:
        beds = session.query(Bed).order_by(Bed.department_id, Bed.bed_code).all()
        records = [{"Bed ID": row.bed_code, "Department": row.department.name, "Status": row.status} for row in beds]
    finally:
        session.close()
    frame = _df(records)
    counts = frame["Status"].value_counts().to_dict() if not frame.empty else {}
    total = len(frame)
    occupied = counts.get("Occupied", 0)
    cols = st.columns(5)
    for col, label, value in zip(cols, ["Total beds", "Available", "Occupied", "Reserved", "Occupancy"], [total, counts.get("Available", 0), occupied, counts.get("Reserved", 0), f"{occupied / total * 100:.1f}%" if total else "0%"]):
        col.metric(label, value)
    left, right = st.columns(2)
    with left:
        st.plotly_chart(px.pie(frame, names="Status", hole=.5, color="Status", color_discrete_map={"Occupied": "#2878d0", "Available": "#20b486", "Reserved": "#f2b84b"}), use_container_width=True)
    with right:
        dept_frame = frame.groupby(["Department", "Status"]).size().reset_index(name="Beds") if not frame.empty else pd.DataFrame()
        if not dept_frame.empty:
            st.plotly_chart(px.bar(dept_frame, x="Department", y="Beds", color="Status", barmode="stack", color_discrete_map={"Occupied": "#2878d0", "Available": "#20b486", "Reserved": "#f2b84b"}), use_container_width=True)
    st.subheader("Update simulated bed status")
    st.caption("Changes persist to the local SQLite database. This does not assign a patient to a bed.")
    editable = frame.copy()
    edited = st.data_editor(editable, hide_index=True, use_container_width=True, disabled=["Bed ID", "Department"], column_config={"Status": st.column_config.SelectboxColumn(options=["Available", "Occupied", "Reserved"], required=True)}, key="bed_editor")
    if st.button("Save bed status changes", type="primary"):
        changed = edited[edited["Status"] != frame["Status"]]
        session = _session()
        try:
            for _, row in changed.iterrows():
                bed = session.query(Bed).filter_by(bed_code=row["Bed ID"]).one()
                bed.status = row["Status"]
            if not changed.empty:
                session.flush()
                for department_row in session.query(Department).all():
                    dept_beds = session.query(Bed).filter_by(department_id=department_row.id).all()
                    session.add(BedSnapshot(
                        department_id=department_row.id,
                        total=len(dept_beds),
                        occupied=sum(bed.status == "Occupied" for bed in dept_beds),
                        available=sum(bed.status == "Available" for bed in dept_beds),
                        reserved=sum(bed.status == "Reserved" for bed in dept_beds),
                    ))
            session.commit()
            st.success(f"Saved {len(changed)} bed status update(s).")
            _run_agents()
            st.rerun()
        except Exception as exc:
            session.rollback()
            st.error(f"Could not save bed updates: {exc}")
        finally:
            session.close()


def _staff_management():
    _hero("Staff Management", "Review fictional staff availability and distribution; administrators control demo updates.")
    _safety_notice()
    session = _session()
    try:
        rows = session.query(Staff).order_by(Staff.department_id, Staff.staff_code).all()
        records = [{"Staff ID": row.staff_code, "Staff Name": row.display_name, "Designation": row.designation, "Department": row.department.name, "Availability": row.availability, "Shift": row.shift} for row in rows]
    finally:
        session.close()
    frame = _df(records)
    search, department, designation = st.columns([1.2, 1, 1])
    text = search.text_input("Search demo staff", placeholder="Staff ID or role")
    dept = department.selectbox("Department filter", ["All"] + list(DEPARTMENTS))
    role = designation.selectbox("Designation", ["All", "Doctor", "Nurse"])
    filtered = frame
    if text:
        filtered = filtered[filtered.astype(str).apply(lambda col: col.str.contains(text, case=False, na=False)).any(axis=1)]
    if dept != "All":
        filtered = filtered[filtered["Department"] == dept]
    if role != "All":
        filtered = filtered[filtered["Designation"] == role]
    available = int((frame["Availability"] == "Available").sum()) if not frame.empty else 0
    a, b, c = st.columns(3)
    a.metric("Demo roster", len(frame))
    b.metric("Available", available)
    c.metric("Availability", f"{available / len(frame) * 100:.1f}%" if len(frame) else "0%")
    distribution = frame.groupby(["Department", "Designation"]).size().reset_index(name="Staff") if not frame.empty else pd.DataFrame()
    if not distribution.empty:
        st.plotly_chart(px.bar(distribution, x="Department", y="Staff", color="Designation", barmode="group", color_discrete_sequence=["#2684d8", "#08a9bd"]), use_container_width=True)
    st.subheader("Staff roster")
    st.caption("Availability changes are demo-only. No staff assignments or clinical duties are created.")
    st.dataframe(filtered, hide_index=True, use_container_width=True)
    edited = st.data_editor(frame, hide_index=True, use_container_width=True, disabled=["Staff ID", "Staff Name", "Designation", "Department", "Shift"], column_config={"Availability": st.column_config.SelectboxColumn(options=["Available", "Busy", "Off duty"], required=True)}, key="staff_editor")
    if st.button("Save staff availability changes", type="primary"):
        changed = edited[edited["Availability"] != frame["Availability"]]
        session = _session()
        try:
            for _, row in changed.iterrows():
                person = session.query(Staff).filter_by(staff_code=row["Staff ID"]).one()
                person.availability = row["Availability"]
            session.commit()
            st.success(f"Saved {len(changed)} availability update(s).")
            _run_agents()
            st.rerun()
        except Exception as exc:
            session.rollback()
            st.error(f"Could not save staff updates: {exc}")
        finally:
            session.close()


def _forecast_chart():
    forecast = _agent_data("demand_forecasting")
    records = forecast.get("history", []) + forecast.get("forecast", [])
    if records:
        frame = pd.DataFrame(records)
        fig = px.line(frame, x="date", y="arrivals", color="kind", markers=True, color_discrete_map={"Historical": "#2b78ca", "Forecast": "#10a6b3"}, labels={"date": "Date", "arrivals": "Patient arrivals", "kind": ""})
        st.plotly_chart(fig, use_container_width=True)
        return forecast
    st.info("Run all AI agents to train the local model on historical demo visits.")
    return {}


def _demand_forecasting():
    _hero("Demand Forecasting", "Local machine-learning estimates based on the simulated historical visit database.")
    _safety_notice()
    st.warning("Forecasts are estimates, not guaranteed predictions. This small simulated dataset is for operational demonstration only and must not be used for clinical decisions.")
    forecast = _forecast_chart()
    if forecast:
        c1, c2, c3 = st.columns(3)
        c1.metric("Estimated daily arrivals", forecast["mean_daily_forecast"])
        c2.metric("Estimated peak date", forecast["peak_date"])
        c3.metric("Peak estimated demand", forecast["peak_demand"])
        st.markdown(f"**Model:** {forecast['method']}")
        st.caption(forecast["limitations"])
        st.subheader("Department estimates")
        dept_frame = pd.DataFrame([{"Department": name, "Estimated arrivals": value} for name, value in forecast.get("department_forecast", {}).items()])
        if not dept_frame.empty:
            st.plotly_chart(px.bar(dept_frame, x="Department", y="Estimated arrivals", color="Estimated arrivals", color_continuous_scale=["#a6d9e8", "#1682c5"]), use_container_width=True)
        st.caption("Department shares are estimated from recent simulated visit proportions.")


def _resource_optimization():
    _hero("Resource Optimization", "Explainable operational suggestions. Nothing is executed automatically.")
    _safety_notice()
    records = _agent_data("resource_optimization").get("recommendations", [])
    session = _session()
    try:
        saved = session.query(Recommendation).order_by(Recommendation.created_at.desc()).all()
        if saved:
            records = [{
                "id": row.id, "title": row.title, "problem": row.problem,
                "analysis": row.analysis, "action": row.action,
                "expected_benefit": row.expected_benefit, "priority": row.priority,
                "status": row.status,
            } for row in saved]
    finally:
        session.close()
    if not records:
        st.info("Run the AI agents to create recommendations from current operational data.")
        return
    for index, item in enumerate(records):
        with st.container(border=True):
            title = item["title"]
            severity = str(item.get("priority", "Low")).lower()
            st.markdown(f"### {title} &nbsp; <span class='badge {severity}'>{item.get('priority', 'Low').upper()}</span>", unsafe_allow_html=True)
            st.markdown(f"**Problem:** {item['problem']}")
            st.markdown(f"**Analysis:** {item['analysis']}")
            st.markdown(f"**Recommendation:** {item['action']}")
            st.markdown(f"**Expected operational benefit:** {item['expected_benefit']}")
            rec_id = item.get("id")
            status = item.get("status", "Pending Review")
            st.caption(f"Approval workflow: {status}")
            if rec_id and status == "Pending Review":
                left, right = st.columns([1, 5])
                with left:
                    choice = st.selectbox("Review decision", ["Pending Review", "Approved", "Rejected", "Completed"], key=f"rec_{rec_id}")
                with right:
                    if st.button("Save administrator decision", key=f"rec_save_{rec_id}"):
                        session = _session()
                        try:
                            session.query(Recommendation).filter_by(id=rec_id).one().status = choice
                            session.commit()
                            st.success("Decision saved. The recommendation has not been executed.")
                            st.rerun()
                        except Exception as exc:
                            session.rollback()
                            st.error(f"Could not save review decision: {exc}")
                        finally:
                            session.close()
    st.caption("Approving a recommendation records review only; operational actions remain outside the prototype.")


def _emergency_simulation():
    _hero("Emergency Simulation", "Explore operational pressure scenarios using reversible, fictional data overlays.")
    _safety_notice()
    st.warning("Operational demonstration only — not an emergency medical response, clinical triage, or patient-care system.")
    st.markdown("### Configure scenario")
    scenario = st.selectbox("Scenario", ["Sudden increase in arrivals", "Emergency department workload surge", "Reduced staff availability", "Limited bed capacity", "Multi-department high demand", "Custom scenario"])
    defaults = {
        "Sudden increase in arrivals": (1.5, 0, 0),
        "Emergency department workload surge": (1.35, 10, 5),
        "Reduced staff availability": (1.0, 35, 0),
        "Limited bed capacity": (1.0, 0, 30),
        "Multi-department high demand": (1.7, 20, 20),
        "Custom scenario": (1.0, 0, 0),
    }
    default_demand, default_staff, default_capacity = defaults[scenario]
    left, middle, right = st.columns(3)
    demand = left.slider("Arrival demand multiplier", 1.0, 3.0, float(default_demand), 0.05)
    staff_reduction = middle.slider("Available staff reduction (%)", 0, 80, int(default_staff), 5)
    capacity_reduction = right.slider("Available bed reduction (%)", 0, 80, int(default_capacity), 5)
    if st.button("Run operational simulation", type="primary"):
        try:
            with st.spinner("Applying scenario overlay and rerunning agents..."):
                _set_agent_results(AgentOrchestrator().simulate(scenario, demand, staff_reduction, capacity_reduction))
            st.success("Simulation saved. Its overlay remains active until deactivated or replaced.")
        except Exception as exc:
            st.error(f"Simulation could not be completed: {exc}")
    session = _session()
    try:
        active = session.query(SimulationHistory).filter_by(active=True).order_by(SimulationHistory.id.desc()).first()
        history = session.query(SimulationHistory).order_by(SimulationHistory.id.desc()).limit(10).all()
    finally:
        session.close()
    if active:
        st.markdown(f"### Active scenario: {active.scenario}")
        baseline = AgentOrchestrator().snapshot(include_simulation=False)
        normal_data = {
            "patients": len([p for p in baseline["patients"] if p["status"] in ("Waiting", "In Progress", "Admitted")]),
            "beds": sum(b["status"] == "Occupied" for b in baseline["beds"]),
            "staff": sum(p["availability"] == "Available" for p in baseline["staff"]),
        }
        snapshot = AgentOrchestrator().snapshot()
        simulated = {
            "patients": len([p for p in snapshot["patients"] if p["status"] in ("Waiting", "In Progress", "Admitted")]),
            "beds": sum(b["status"] == "Occupied" for b in snapshot["beds"]),
            "staff": sum(p["availability"] == "Available" for p in snapshot["staff"]),
        }
        compare = pd.DataFrame([
            {"Measure": "Active patient records", "Normal": normal_data["patients"], "Simulated": simulated["patients"]},
            {"Measure": "Occupied beds", "Normal": normal_data["beds"], "Simulated": simulated["beds"]},
            {"Measure": "Available demo staff", "Normal": normal_data["staff"], "Simulated": simulated["staff"]},
        ])
        st.plotly_chart(px.bar(compare, x="Measure", y=["Normal", "Simulated"], barmode="group", color_discrete_sequence=["#31b889", "#e98e45"]), use_container_width=True)
        st.markdown("### Simulation findings")
        for key in ("patient_flow", "bed_capacity", "staff_availability", "resource_optimization"):
            findings = _agent_data(key)
            if key == "patient_flow" and findings:
                st.write(f"- **Queue:** {findings.get('waiting_patients')} waiting; average wait {findings.get('average_wait_minutes')} min.")
            if key == "bed_capacity" and findings:
                st.write(f"- **Capacity:** {findings.get('occupancy_pct')}% occupancy; {findings.get('available_beds')} available in simulated view.")
            if key == "staff_availability" and findings:
                st.write(f"- **Staff pressure:** {len(findings.get('shortage_departments', []))} department(s) flagged for administrator review.")
            if key == "resource_optimization" and findings:
                for rec in findings.get("recommendations", []):
                    st.write(f"- **{rec['priority']} — {rec['title']}:** {rec['action']}")
        if st.button("Deactivate simulation and restore normal conditions"):
            AgentOrchestrator.deactivate_simulation()
            _run_agents()
            st.rerun()
    if history:
        with st.expander("Simulation history"):
            st.dataframe(pd.DataFrame([{"Scenario": row.scenario, "Demand multiplier": row.demand_multiplier, "Staff reduction %": row.staff_reduction_pct, "Bed reduction %": row.capacity_reduction_pct, "Active": row.active, "Created": row.created_at} for row in history]), hide_index=True, use_container_width=True)


def _agent_center():
    _hero("AI Agent Center", "Six focused agents communicate through the central operations orchestrator.")
    _safety_notice()
    results = st.session_state.get("agent_results", {})
    if st.button("RUN ALL AI AGENTS", type="primary"):
        _run_agents()
        results = st.session_state.get("agent_results", {})
    keys = list(AGENT_META)
    for start in range(0, len(keys), 2):
        columns = st.columns(2)
        for col, key in zip(columns, keys[start:start + 2]):
            name, responsibility = AGENT_META[key]
            result = results.get(key, {})
            status = result.get("status", "Active")
            payload = result.get("data", {})
            findings = escape(_agent_findings(payload))
            alert_count = len(payload.get("alerts", []))
            with col:
                st.markdown(f'<div class="agent-card"><h3>🤖 {escape(name)}</h3><div class="small-muted">{escape(responsibility)}</div><p><strong>Status:</strong> {escape(status)} &nbsp; · &nbsp; {escape(st.session_state.get("agent_last_run", "Awaiting execution"))}</p><p><strong>Latest finding:</strong> {findings}<br><strong>Alerts generated:</strong> {alert_count}</p></div>', unsafe_allow_html=True)
                if st.button("Run Agent", key=f"run_{key}"):
                    try:
                        updated = AgentOrchestrator().run_agent(key)
                        combined = dict(st.session_state.get("agent_results", {}))
                        combined.update(updated)
                        _set_agent_results(combined)
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Agent execution failed: {exc}")
                with st.expander("View analysis"):
                    st.json(payload if payload else result.get("error", "No analysis yet. Run the orchestrator."))
                with st.expander("View execution history"):
                    session = _session()
                    try:
                        history = session.query(AgentLog).filter_by(agent_name=name).order_by(AgentLog.executed_at.desc()).limit(10).all()
                        history_rows = [{"Timestamp": row.executed_at, "Task": row.task, "Status": row.status, "Summary": row.output_summary} for row in history]
                    finally:
                        session.close()
                    if history_rows:
                        st.dataframe(pd.DataFrame(history_rows), hide_index=True, use_container_width=True)
                    else:
                        st.info("No execution history yet.")
    st.subheader("Agent communication flow")
    st.markdown("Operational database → Flow / Bed / Staff / Forecast agents → Resource Optimization → Operations Coordination → persisted alerts, logs, and recommendations.")
    st.subheader("Execution history")
    session = _session()
    try:
        logs = session.query(AgentLog).order_by(AgentLog.executed_at.desc()).limit(30).all()
        records = [{"Agent": row.agent_name, "Timestamp": row.executed_at, "Task": row.task, "Status": row.status, "Output summary": row.output_summary} for row in logs]
    finally:
        session.close()
    if records:
        st.dataframe(pd.DataFrame(records), hide_index=True, use_container_width=True)
    else:
        st.info("Execution records appear after the first agent run.")


def _show_alerts(limit=None, severity="All", department="All"):
    session = _session()
    try:
        query = session.query(Alert).order_by(Alert.created_at.desc())
        if severity != "All":
            query = query.filter_by(severity=severity)
        if department != "All":
            query = query.filter_by(department=department)
        rows = query.limit(limit).all() if limit else query.all()
        records = [{"Alert ID": f"ALT-{row.id:04d}", "Title": row.title, "Description": row.description, "Department": row.department, "Severity": row.severity, "Generated by": row.generated_by, "Timestamp": row.created_at, "Status": row.status} for row in rows]
    finally:
        session.close()
    if not records:
        st.success("No alerts match the selected filters.")
        return
    frame = pd.DataFrame(records)
    if limit is None:
        st.dataframe(frame, hide_index=True, use_container_width=True)
        alert_ids = {f"ALT-{row.id:04d}": row.id for row in rows}
        selected = st.selectbox("Select alert to update", list(alert_ids))
        new_status = st.selectbox("Alert status", ["New", "Acknowledged", "Resolved"])
        if st.button("Save alert status"):
            session = _session()
            try:
                session.query(Alert).filter_by(id=alert_ids[selected]).one().status = new_status
                session.commit()
                st.success("Alert status updated.")
                st.rerun()
            except Exception as exc:
                session.rollback()
                st.error(f"Could not update alert: {exc}")
            finally:
                session.close()
    else:
        for _, row in frame.iterrows():
            severity_class = str(row["Severity"]).lower()
            st.markdown(f'<div class="panel" style="margin:.45rem 0"><strong>{row["Title"]}</strong> &nbsp; <span class="badge {severity_class}">{row["Severity"].upper()}</span><br><span class="small-muted">{row["Department"]} · {row["Generated by"]} · {row["Timestamp"]}</span><br>{row["Description"]}</div>', unsafe_allow_html=True)


def _alerts():
    _hero("Alerts & Notifications", "Centralized operational alert review and status tracking.")
    _safety_notice()
    severity_col, department_col = st.columns(2)
    severity = severity_col.selectbox("Severity", ["All", "Critical", "High", "Medium", "Low"])
    department = department_col.selectbox("Department", ["All", "Hospital-wide"] + list(DEPARTMENTS))
    _show_alerts(severity=severity, department=department)


def _analytics():
    _hero("Reports & Analytics", "Interactive summaries calculated from the hospital demo database.")
    _safety_notice()
    session = _session()
    try:
        visits = session.query(PatientVisit).all()
        patients = session.query(Patient).all()
        beds = session.query(Bed).all()
        staff = session.query(Staff).all()
        departments = session.query(Department).all()
        patient_frame = pd.DataFrame([{"Department": p.department.name, "Arrival": p.arrival_time, "Status": p.status, "Wait": p.waiting_minutes} for p in patients])
        visit_frame = pd.DataFrame([{"Department": v.department.name, "Arrival": v.arrival_time, "Discharge": v.discharge_time} for v in visits])
        bed_frame = pd.DataFrame([{"Department": b.department.name, "Status": b.status} for b in beds])
        staff_frame = pd.DataFrame([{"Department": p.department.name, "Role": p.designation, "Available": p.availability == "Available"} for p in staff])
    finally:
        session.close()
    if not visit_frame.empty:
        visit_frame["Day"] = pd.to_datetime(visit_frame["Arrival"]).dt.date
        admissions = visit_frame.groupby("Day").size().reset_index(name="Admissions")
        st.subheader("Patient arrivals and admissions")
        st.plotly_chart(px.line(admissions, x="Day", y="Admissions", markers=True, color_discrete_sequence=["#287bd0"]), use_container_width=True)
        discharged = visit_frame.dropna(subset=["Discharge"]).copy()
        if not discharged.empty:
            discharged["Day"] = pd.to_datetime(discharged["Discharge"]).dt.date
            discharge_counts = discharged.groupby("Day").size().reset_index(name="Discharges")
            st.subheader("Patient discharge trend")
            st.plotly_chart(px.area(discharge_counts, x="Day", y="Discharges", color_discrete_sequence=["#22ad86"]), use_container_width=True)
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Department workload")
        if not patient_frame.empty:
            workload = patient_frame[patient_frame["Status"].isin(["Waiting", "In Progress", "Admitted"])].groupby("Department").size().reset_index(name="Active patients")
            st.plotly_chart(px.bar(workload, x="Department", y="Active patients", color="Active patients", color_continuous_scale=["#a3d8e7", "#176dc4"]), use_container_width=True)
    with col2:
        st.subheader("Bed occupancy by department")
        if not bed_frame.empty:
            occupancy = bed_frame.groupby(["Department", "Status"]).size().reset_index(name="Beds")
            st.plotly_chart(px.bar(occupancy, x="Department", y="Beds", color="Status", barmode="stack"), use_container_width=True)
        session = _session()
        try:
            snapshots = session.query(BedSnapshot).order_by(BedSnapshot.recorded_at).all()
            snapshot_rows = [{
                "Timestamp": row.recorded_at,
                "Department": row.department.name,
                "Occupancy %": round(row.occupied / row.total * 100, 1) if row.total else 0,
            } for row in snapshots]
        finally:
            session.close()
        st.subheader("Bed occupancy history")
        if snapshot_rows:
            st.plotly_chart(px.line(pd.DataFrame(snapshot_rows), x="Timestamp", y="Occupancy %", color="Department", markers=True), use_container_width=True)
            st.caption("Snapshots are recorded when demo bed data is seeded or updated; this is not a continuous sensor feed.")
        else:
            st.info("No bed status snapshots have been recorded.")
    st.subheader("Staff availability")
    if not staff_frame.empty:
        utilization = staff_frame.groupby(["Department", "Role"])["Available"].mean().reset_index()
        utilization["Availability %"] = (utilization["Available"] * 100).round(1)
        st.plotly_chart(px.bar(utilization, x="Department", y="Availability %", color="Role", barmode="group", range_y=[0, 100]), use_container_width=True)
    st.subheader("Demand forecast")
    forecast = _agent_data("demand_forecasting")
    if forecast:
        forecast_frame = pd.DataFrame(forecast.get("history", [])[-14:] + forecast.get("forecast", []))
        if not forecast_frame.empty:
            st.plotly_chart(px.line(forecast_frame, x="date", y="arrivals", color="kind", markers=True), use_container_width=True)
    else:
        st.caption("Run the agents to include the latest forecast.")
    report_rows = [
        {"Metric": "Active patients", "Value": int(patient_frame["Status"].isin(["Waiting", "In Progress", "Admitted"]).sum()) if not patient_frame.empty else 0},
        {"Metric": "Waiting patients", "Value": int((patient_frame["Status"] == "Waiting").sum()) if not patient_frame.empty else 0},
        {"Metric": "Total beds", "Value": len(bed_frame)},
        {"Metric": "Occupied beds", "Value": int((bed_frame["Status"] == "Occupied").sum()) if not bed_frame.empty else 0},
        {"Metric": "Available staff", "Value": int(staff_frame["Available"].sum()) if not staff_frame.empty else 0},
        {"Metric": "Average waiting time (minutes)", "Value": round(float(patient_frame.loc[patient_frame["Status"].isin(["Waiting", "In Progress", "Admitted"]), "Wait"].mean()), 1) if not patient_frame.empty else 0},
    ]
    report = pd.DataFrame(report_rows)
    st.download_button("Download operational summary (CSV)", report.to_csv(index=False).encode("utf-8"), "medicommand-operational-summary.csv", "text/csv", type="primary")
    st.download_button("Download patient arrival history (CSV)", visit_frame.to_csv(index=False).encode("utf-8"), "medicommand-arrival-history.csv", "text/csv")


def _settings():
    _hero("Settings", "Tune prototype alert thresholds and review local demo configuration.")
    _safety_notice()
    session = _session()
    try:
        warning = session.get(AppSetting, "occupancy_warning")
        critical = session.get(AppSetting, "occupancy_critical")
        warning_value = int(warning.value) if warning else 85
        critical_value = int(critical.value) if critical else 95
    finally:
        session.close()
    with st.form("threshold_settings"):
        warning_new = st.slider("Bed occupancy warning threshold (%)", 50, 98, warning_value)
        critical_new = st.slider("Bed occupancy critical threshold (%)", warning_new + 1, 100, max(critical_value, warning_new + 1))
        submitted = st.form_submit_button("Save thresholds", type="primary")
    if submitted:
        session = _session()
        try:
            for key, value in (("occupancy_warning", warning_new), ("occupancy_critical", critical_new)):
                setting = session.get(AppSetting, key)
                if setting:
                    setting.value = str(value)
                else:
                    session.add(AppSetting(key=key, value=str(value)))
            session.commit()
            st.success("Thresholds saved to SQLite.")
            _run_agents()
        except Exception as exc:
            session.rollback()
            st.error(f"Could not save settings: {exc}")
        finally:
            session.close()
    st.markdown("### Demo environment")
    st.write(f"- Database: local SQLite (`data/medicommand.db`)")
    st.write(f"- Seed departments: {', '.join(DEPARTMENTS)}")
    st.write("- The seed routine runs once and does not duplicate records.")
    st.write("- Use **Emergency Simulation** to create and deactivate a reversible operational overlay.")
    st.write("- The app makes no paid API or external AI service calls.")


def main():
    st.set_page_config(page_title=APP_NAME, page_icon="🏥", layout="wide", initial_sidebar_state="expanded")
    init_db()
    seed_demo_data()
    if "agent_results" not in st.session_state:
        _run_agents()
    page = _layout()
    routes = {
        "Command Center": _command_center,
        "Patient Flow": _patient_flow,
        "Bed Management": _bed_management,
        "Staff Management": _staff_management,
        "Demand Forecasting": _demand_forecasting,
        "Resource Optimization": _resource_optimization,
        "Emergency Simulation": _emergency_simulation,
        "AI Agent Center": _agent_center,
        "Alerts & Notifications": _alerts,
        "Reports & Analytics": _analytics,
        "Settings": _settings,
    }
    routes[page]()


if __name__ == "__main__":
    main()
