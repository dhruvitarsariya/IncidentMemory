
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timezone

from backend.database import Base, engine

# Import models before creating database tables
from backend.models import log_model
from backend.models import incident_model
from backend.models import service_dependency_model
from backend.models import alert_model

# Import API routers
from backend.api.logs import router as logs_router
from backend.api.analysis import router as analysis_router
from backend.api.incidents import router as incidents_router
from backend.api.correlation import router as correlation_router
from backend.api.dependencies import router as dependencies_router
from backend.api.alerts import router as alerts_router


# Create database tables
Base.metadata.create_all(bind=engine)


# Create FastAPI application
app = FastAPI(
    title="IncidentMemory API",
    description="Enterprise Incident Intelligence Platform",
    version="0.1.0"
)
# Allow the React frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers exactly once
app.include_router(logs_router)
app.include_router(analysis_router)
app.include_router(incidents_router)
app.include_router(correlation_router)
app.include_router(dependencies_router)
app.include_router(alerts_router)


# Home route
@app.get("/")
def home():
    return {
        "project": "IncidentMemory",
        "message": "IncidentMemory API is running",
        "version": "0.1.0"
    }


# Health-check route
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "IncidentMemory API",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
