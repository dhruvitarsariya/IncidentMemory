# IncidentMemory — Enterprise Incident Intelligence Platform

An intelligent incident investigation platform designed to analyze production incidents, identify relationships between affected services, correlate related events, and generate evidence-supported root-cause hypotheses.

## Overview

Modern software systems contain multiple interconnected services. When failures occur, engineers often need to investigate large amounts of incident information to understand what happened and which services may be responsible.

IncidentMemory aims to simplify this investigation process by combining incident analysis, temporal correlation, service dependency analysis, and explainable root-cause ranking.

The goal is to help engineers move from isolated incident records toward structured, evidence-supported investigations.

## Current Features

- **Incident Management:** Ingest and retrieve incident records.
- **Anomaly Detection:** Identify unusual incident patterns.
- **Temporal Correlation:** Find incidents that may be related based on their timing.
- **Service Dependency Analysis:** Analyze relationships between interconnected services.
- **Impact Analysis:** Identify potentially affected services.
- **Root-Cause Hypotheses:** Rank possible root causes using explainable heuristic scoring.
- **REST API:** Access investigation functionality through FastAPI.
- **Automated Testing:** Validate backend functionality using Pytest.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python |
| API Framework | FastAPI |
| Data Processing | Pandas, NumPy |
| Machine Learning Utilities | Scikit-learn |
| Database | SQLite |
| Data Validation | Pydantic |
| Testing | Pytest |
| API Documentation | Swagger / OpenAPI |
| Version Control | Git and GitHub |

## System Architecture

The current implementation follows a modular backend architecture.

```text
                IncidentMemory
                      |
                FastAPI Backend
                      |
             API and Validation Layer
                      |
               Service Layer
                      |
       +--------------+--------------+
       |              |              |
  Incident       Correlation     Dependency
  Management       Analysis       Analysis
       |              |              |
       +--------------+--------------+
                      |
              Root-Cause Analysis
                      |
               SQLite Database
                      |
             Investigation Results
```

## Project Structure

```text
IncidentMemory/
│
├── backend/
│   ├── main.py
│   ├── services/
│   └── ...
│
├── tests/
│
├── generate_test_data.py
├── generate_correlation_test_data.py
├── requirements.txt
├── .gitignore
└── README.md
```

The backend is organized into separate modules for API handling and investigation logic.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/dhruvitarsariya/IncidentMemory.git
cd IncidentMemory
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Start the backend server

```bash
python -m uvicorn backend.main:app --reload
```

### 6. Open API documentation

Visit:

http://127.0.0.1:8000/docs

The Swagger interface allows you to explore and test the available API endpoints.

## Testing

Run the automated test suite:

```bash
python -m pytest -v
```

The project has previously passed **16 automated tests** in its development environment.

## Root-Cause Analysis: Important Design Note

IncidentMemory currently uses heuristic-based scoring to rank possible root causes.

The ranking considers service dependency relationships and temporal evidence.

These scores represent investigation rankings, not statistically calibrated probabilities. A correlation between incidents does not independently establish causation.

The system is intended to support engineering investigations rather than replace human verification.

## Development Roadmap

- [x] FastAPI backend foundation
- [x] Incident management
- [x] Temporal incident correlation
- [x] Service dependency analysis
- [x] Root-cause hypothesis ranking
- [x] Automated backend tests
- [x] Public GitHub repository
- [ ] Professional architecture documentation
- [ ] Database-backed dynamic service dependency management
- [ ] Historical incident similarity retrieval
- [ ] Advanced evidence-based root-cause analysis
- [ ] Preventive test recommendations
- [ ] React-based investigation dashboard
- [ ] PostgreSQL integration
- [ ] Docker-based deployment

## Project Status

**Status:** Active Development

IncidentMemory is an evolving engineering project focused on incident intelligence, service reliability, and explainable investigation workflows.

## Author

Developed as an independent Computer Engineering project.

GitHub: https://github.com/dhruvitarsariya