from fastapi import FastAPI
from datetime import datetime, timezone

from backend.api.logs import router as logs_router
from backend.database import Base, engine
from backend.models import log_model
from backend.models import incident_model
from backend.api.incidents import router as incidents_router
from backend.api.correlation import router as correlation_router
# Create database tables
Base.metadata.create_all(bind=engine)

# Create the FastAPI application
app = FastAPI(
    title="IncidentMemory API",
    description="Enterprise Incident Intelligence Platform",
    version="0.1.0"
)

# Connect the log ingestion API
app.include_router(logs_router)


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
from backend.api.analysis import router as analysis_router
app.include_router(analysis_router)
app.include_router(logs_router)
app.include_router(analysis_router)
app.include_router(incidents_router)
app.include_router(logs_router)
app.include_router(analysis_router)
app.include_router(incidents_router)
app.include_router(correlation_router)