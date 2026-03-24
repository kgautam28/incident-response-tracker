# Incident Response Tracker

An end-to-end incident management application built for Technical Program Managers and SRE teams. Track incidents from detection through postmortem, with timeline logging, action item follow-ups, and MTTR analytics.

## Problem Statement

Effective incident management requires structured tracking across the entire incident lifecycle — detection, triage, mitigation, resolution, and postmortem. Most teams cobble together Slack threads, spreadsheets, and docs. This tool provides a unified system purpose-built for the incident response workflow.

## Features

- **Incident Dashboard** — Overview with severity breakdown, monthly trends, and MTTR KPIs
- **Incident Lifecycle** — Track status through Open > Triaged > Mitigating > Resolved > Postmortem Complete
- **Timeline Tracking** — Chronological event log for each incident (detection, investigation, mitigation steps)
- **Action Items** — Post-incident follow-ups with priority, assignee, and due dates
- **Analytics** — MTTR by severity, detection method breakdown, action item completion rates
- **Sample Data** — Pre-seeded with realistic incident scenarios for demonstration

## Architecture

```mermaid
graph TD
    A[Flask Web App] --> B[SQLite Database]
    A --> C[Jinja2 Templates]
    C --> D[Dashboard View]
    C --> E[Incident Detail View]
    C --> F[Analytics View]
    C --> G[New Incident Form]
    D --> H[Chart.js Visualizations]
    F --> H
    B --> I[Incidents Table]
    B --> J[Timeline Events Table]
    B --> K[Action Items Table]
```

## Incident Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Open: Incident Created
    Open --> Triaged: Severity Assessed
    Triaged --> Mitigating: Response Started
    Mitigating --> Resolved: Service Restored
    Resolved --> PostmortemComplete: Review Done
    PostmortemComplete --> [*]
```

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Flask (Python) |
| Database | SQLite |
| Templates | Jinja2 |
| Charts | Chart.js |
| Styling | Custom CSS |

## Setup

```bash
# Clone the repository
git clone https://github.com/kgautam28/incident-response-tracker.git
cd incident-response-tracker

# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

The app starts at `http://localhost:5000` with pre-seeded sample data.

## Project Structure

```
incident-response-tracker/
├── app.py                      # Flask application with routes
├── models.py                   # Database models, schema, and seed data
├── requirements.txt            # Python dependencies
├── templates/
│   ├── base.html               # Base layout with nav and styling
│   ├── dashboard.html          # Main dashboard with KPIs and charts
│   ├── incident_detail.html    # Individual incident view with timeline
│   ├── new_incident.html       # Incident creation form
│   └── analytics.html          # MTTR and detection analytics
└── static/                     # Static assets
```

## Author

**Gautam Katta** — Technical Program Manager
