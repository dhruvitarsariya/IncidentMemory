
import os
from datetime import datetime, timezone

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from backend.database import Base, engine
from backend.auth import require_authenticated_session

# Import models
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
from backend.api.auth import router as auth_router


# Create FastAPI application
app = FastAPI(
    title="IncidentMemory API",
    description="Enterprise Incident Intelligence Platform",
    version="0.1.0"
)


# Configure CORS
allowed_origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
).split(",")

allowed_origins = [
    origin.strip().rstrip("/")
    for origin in allowed_origins
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=[
        "Content-Type",
        "X-CSRF-Token",
    ],
)


# Public authentication routes
app.include_router(auth_router)


# Protect all application API routers
protected_dependencies = [
    Depends(require_authenticated_session)
]

app.include_router(
    logs_router,
    dependencies=protected_dependencies
)

app.include_router(
    analysis_router,
    dependencies=protected_dependencies
)

app.include_router(
    incidents_router,
    dependencies=protected_dependencies
)

app.include_router(
    correlation_router,
    dependencies=protected_dependencies
)

app.include_router(
    dependencies_router,
    dependencies=protected_dependencies
)

app.include_router(
    alerts_router,
    dependencies=protected_dependencies
)


# Public health endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


# Public home endpoint
@app.get("/")
def home():
    return {
        "message": "IncidentMemory API is running"
    }
