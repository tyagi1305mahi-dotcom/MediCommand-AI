# MEDICOMMAND AI

MEDICOMMAND AI is a local, academic hospital operations command-center prototype. It demonstrates how coordinated rule-based agents and a lightweight local forecasting model can summarize fictional patient flow, bed capacity, staff availability, and demand for administrative review.

> **Safety and privacy:** MEDICOMMAND AI is an academic demonstration prototype. It does not provide medical advice or clinical decision-making. All patient and staff records are fictional. It is not a clinical triage, emergency response, diagnosis, treatment, or staff-assignment system. Operational recommendations are advisory and require administrator review.

## Problem and objectives

Hospital administrators need timely operational visibility into queues, capacity, staffing, and near-term demand. This prototype provides a database-backed dashboard, transparent simulated data, independently executable agents, a central orchestrator, alert and recommendation review workflows, and reversible operational simulations. It does not make clinical decisions or perform operational actions automatically.

## Features

- Eleven working navigation areas: Command Center, Patient Flow, Bed Management, Staff Management, Demand Forecasting, Resource Optimization, Emergency Simulation, AI Agent Center, Alerts & Notifications, Reports & Analytics, and Settings.
- SQLite persistence through SQLAlchemy; fictional sample records are seeded once.
- Six operational agents with per-agent execution logs, resilient orchestration, generated alerts, and explainable findings.
- Local scikit-learn regression forecasting over seeded, fictional visit history.
- Administrator-controlled bed/staff demo updates, alert status tracking, and recommendation approvals.
- Configurable occupancy thresholds, interactive Plotly charts, CSV exports, and reversible simulation overlays.
- No paid APIs, API keys, or network AI calls.

## Multi-agent architecture

`agents/orchestrator.py` takes one database snapshot, executes the four data-monitoring agents, passes their outputs to Resource Optimization, then consolidates results with Operations Coordination. Each independent agent is logged as Completed or Error; a failure does not prevent other agents from running. Alert and recommendation records are written to SQLite.

1. **Patient Flow Monitoring Agent** – department queues, active waits, congestion, bottlenecks, and flow alerts.
2. **Bed Capacity Agent** – occupied, available, and reserved beds, department occupancy, threshold alerts.
3. **Staff Availability Agent** – fictional doctor/nurse availability, department distribution, shortage review prompts. It never assigns staff.
4. **Demand Forecasting Agent** – scikit-learn linear regression with weekday seasonality, trained on the app's simulated arrival history.
5. **Resource Optimization Agent** – combines agent outputs into explainable, prioritized recommendations for administrator review.
6. **Operations Coordination Agent** – consolidates status, highlights incomplete agent results, and publishes operational insights.

Individual monitoring agents can be run from AI Agent Center; the orchestrator button runs the coordinated pipeline. Resource Optimization and Operations Coordination depend on coordinated inputs and therefore execute with the full pipeline.

## Database

SQLAlchemy models create the following SQLite tables on first launch:

- `departments`, `patients`, `beds`, `staff`
- `patient_visits`, `bed_status_snapshots`, `alerts`, `agent_logs`, `recommendations`
- `simulation_history`, `app_settings`

The seed routine is idempotent: if departments exist, it does not add another demo dataset. The app database is created locally at `data/medicommand.db`. Patient identifiers use `DEMO-` codes and contain no patient names or real-world patient details.

## Project structure

```text
medicommand_ai/
├── app.py
├── agents/
│   ├── bed_capacity_agent.py
│   ├── demand_forecasting_agent.py
│   ├── operations_coordination_agent.py
│   ├── orchestrator.py
│   ├── patient_flow_agent.py
│   ├── resource_optimization_agent.py
│   └── staff_availability_agent.py
├── assets/style.css
├── config/settings.py
├── database/
│   ├── db.py
│   ├── models.py
│   └── seed_data.py
├── data/                 # Created locally on first launch
├── tests/test_system.py
├── requirements.txt
└── README.md
```

## Installation and run (Windows PowerShell)

From the existing workspace root:

```powershell
cd "C:\Users\Mahi Tyagi\OneDrive\Documents\ResumeAI\medicommand_ai"
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Python 3.10 or later is recommended. Streamlit prints the local URL after startup. The existing ResumeAI workspace at the parent directory is not modified by running this app.

To run the focused integration tests:

```powershell
python -m pytest -q
```

## Screenshots

Screenshots can be captured after starting the application locally. No screenshots are checked into this prototype.

## Limitations and future improvements

- The dataset and forecast are synthetic and small; model performance is not validated for real hospital operations.
- Forecasting uses a transparent regression baseline and does not model holidays, outbreaks, local events, or clinical acuity.
- Simulation is a reversible data overlay for demonstrations, not a capacity-planning model.
- Authentication, roles, audit-grade access control, deployment hardening, and real integrations are not included. Do not deploy with real patient or staff data.
- Bed occupancy history is sampled when the demo inventory is seeded or manually updated, not continuously.
- Charts and UI are intended for a local desktop-width demonstration; production accessibility and responsive browser testing remain future work.
- Future improvements could add larger generated datasets, calibrated forecasts, richer historical occupancy snapshots, accessibility testing, and role-based administrator authentication.
