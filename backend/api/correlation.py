
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.services.incident_correlation import (
    correlate_incidents
)
from backend.services.dependency_analysis import (
    analyze_service_dependencies
)
from backend.services.service_dependencies import (
    find_impacted_services
)
from backend.services.investigation_service import (
    investigate_incidents
)
router = APIRouter()


# Database session dependency
def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# Find temporally related incidents
@router.get("/correlation/analyze")
def analyze_incident_correlation(
    time_window_minutes: int = 15,
    db: Session = Depends(get_db)
):

    if time_window_minutes <= 0:
        raise HTTPException(
            status_code=400,
            detail="Time window must be greater than zero."
        )

    return correlate_incidents(
        db=db,
        time_window_minutes=time_window_minutes
    )
@router.get("/correlation/dependencies")
def analyze_dependencies(
    time_window_minutes: int = 15,
    db: Session = Depends(get_db)
):

    if time_window_minutes <= 0:
        raise HTTPException(
            status_code=400,
            detail="Time window must be greater than zero."
        )

    # First, identify temporally correlated incidents.
    correlation_result = correlate_incidents(
        db=db,
        time_window_minutes=time_window_minutes
    )

    # Then, analyze service dependencies within those groups.
    dependency_result = analyze_service_dependencies(
        correlation_result.get("correlation_groups", [])
    )

    return {
        "message": "Service dependency analysis completed",
        "temporal_correlation": correlation_result,
        "dependency_analysis": dependency_result
    }
@router.get("/services/{service_name}/impact")
def analyze_service_impact(service_name: str):

    impacted_services = find_impacted_services(
        service_name
    )

    return {
        "status": "ANALYSIS_COMPLETED",
        "failed_service": service_name,
        "total_impacted_services": len(impacted_services),
        "impacted_services": impacted_services
    }
@router.get("/investigation/analyze")
def run_investigation(
    time_window_minutes: int = 15,
    db: Session = Depends(get_db)
):

    if time_window_minutes <= 0:
        raise HTTPException(
            status_code=400,
            detail="Time window must be greater than zero."
        )

    return investigate_incidents(
        db=db,
        time_window_minutes=time_window_minutes
    )