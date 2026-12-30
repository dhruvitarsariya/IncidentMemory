
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models.service_dependency_model import ServiceDependency
from backend.schemas.service_dependency import (
    ServiceDependencyCreate,
    ServiceDependencyUpdate
)
from backend.services.service_dependencies import (
    find_circular_dependencies
)
from backend.services.dependency_graph import (
    build_dependency_graph
)

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def validate_dependency(service: str, depends_on: str):
    service = service.strip()
    depends_on = depends_on.strip()

    if not service or not depends_on:
        raise HTTPException(
            status_code=422,
            detail="Service names cannot be empty."
        )

    if service == depends_on:
        raise HTTPException(
            status_code=400,
            detail="A service cannot depend on itself."
        )

    return service, depends_on


@router.post("/dependencies/", status_code=201)
def create_dependency(
    dependency: ServiceDependencyCreate,
    db: Session = Depends(get_db)
):
    service, depends_on = validate_dependency(
        dependency.service,
        dependency.depends_on
    )

    existing = db.query(ServiceDependency).filter(
        ServiceDependency.service == service,
        ServiceDependency.depends_on == depends_on
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="This dependency already exists."
        )

    new_dependency = ServiceDependency(
        service=service,
        depends_on=depends_on
    )

    db.add(new_dependency)
    db.commit()
    db.refresh(new_dependency)

    return {
        "message": "Dependency created successfully",
        "dependency": {
            "id": new_dependency.id,
            "service": new_dependency.service,
            "depends_on": new_dependency.depends_on
        }
    }


@router.get("/dependencies/")
def get_dependencies(
    db: Session = Depends(get_db)
):
    dependencies = (
        db.query(ServiceDependency)
        .order_by(ServiceDependency.id)
        .all()
    )

    return {
        "total_dependencies": len(dependencies),
        "dependencies": [
            {
                "id": item.id,
                "service": item.service,
                "depends_on": item.depends_on
            }
            for item in dependencies
        ]
    }
@router.get("/dependencies/cycles")
def get_circular_dependencies(
    db: Session = Depends(get_db)
):
    circular_groups = find_circular_dependencies(
        db=db
    )

    return {
        "status": "ANALYSIS_COMPLETED",
        "total_cycles": len(circular_groups),
        "circular_dependencies": circular_groups
    }
@router.get("/dependencies/graph")
def get_dependency_graph(
    db: Session = Depends(get_db)
):
    graph = build_dependency_graph(
        db=db
    )

    return {
        "status": "GRAPH_GENERATED",
        "graph": graph
    }
@router.put("/dependencies/{dependency_id}")
def update_dependency(
    dependency_id: int,
    update: ServiceDependencyUpdate,
    db: Session = Depends(get_db)
):
    dependency = db.query(ServiceDependency).filter(
        ServiceDependency.id == dependency_id
    ).first()

    if dependency is None:
        raise HTTPException(
            status_code=404,
            detail="Dependency not found."
        )

    service, depends_on = validate_dependency(
        update.service,
        update.depends_on
    )

    duplicate = db.query(ServiceDependency).filter(
        ServiceDependency.service == service,
        ServiceDependency.depends_on == depends_on,
        ServiceDependency.id != dependency_id
    ).first()

    if duplicate:
        raise HTTPException(
            status_code=409,
            detail="This dependency already exists."
        )

    dependency.service = service
    dependency.depends_on = depends_on

    db.commit()
    db.refresh(dependency)

    return {
        "message": "Dependency updated successfully",
        "dependency": {
            "id": dependency.id,
            "service": dependency.service,
            "depends_on": dependency.depends_on
        }
    }


@router.delete("/dependencies/{dependency_id}")
def delete_dependency(
    dependency_id: int,
    db: Session = Depends(get_db)
):
    dependency = db.query(ServiceDependency).filter(
        ServiceDependency.id == dependency_id
    ).first()

    if dependency is None:
        raise HTTPException(
            status_code=404,
            detail="Dependency not found."
        )

    deleted_record = {
        "id": dependency.id,
        "service": dependency.service,
        "depends_on": dependency.depends_on
    }

    db.delete(dependency)
    db.commit()

    return {
        "message": "Dependency deleted successfully",
        "deleted_dependency": deleted_record
    }
