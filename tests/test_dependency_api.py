
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.main import app
from backend.database import Base
from backend.api.dependencies import get_db


@pytest.fixture
def client(authenticate_client):

    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=test_engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            authenticate_client(test_client)
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()



def test_create_dependency(client):

    response = client.post(
        "/dependencies/",
        json={
            "service": "payment-service",
            "depends_on": "database-service"
        }
    )

    assert response.status_code == 201

    data = response.json()["dependency"]

    assert data["service"] == "payment-service"
    assert data["depends_on"] == "database-service"
    assert data["id"] is not None



def test_list_dependencies(client):

    client.post(
        "/dependencies/",
        json={
            "service": "payment-service",
            "depends_on": "database-service"
        }
    )

    response = client.get("/dependencies/")

    assert response.status_code == 200
    assert response.json()["total_dependencies"] == 1


def test_duplicate_dependency_rejected(client):

    payload = {
        "service": "payment-service",
        "depends_on": "database-service"
    }

    client.post("/dependencies/", json=payload)

    response = client.post("/dependencies/", json=payload)

    assert response.status_code == 409


def test_self_dependency_rejected(client):

    response = client.post(
        "/dependencies/",
        json={
            "service": "payment-service",
            "depends_on": "payment-service"
        }
    )

    assert response.status_code == 400



def test_update_dependency(client):

    create_response = client.post(
        "/dependencies/",
        json={
            "service": "payment-service",
            "depends_on": "database-service"
        }
    )

    dependency_id = create_response.json()["dependency"]["id"]

    response = client.put(
        f"/dependencies/{dependency_id}",
        json={
            "service": "payment-service",
            "depends_on": "inventory-service"
        }
    )

    assert response.status_code == 200

    data = response.json()["dependency"]

    assert data["id"] == dependency_id
    assert data["depends_on"] == "inventory-service"



def test_delete_dependency(client):

    create_response = client.post(
        "/dependencies/",
        json={
            "service": "payment-service",
            "depends_on": "database-service"
        }
    )

    dependency_id = create_response.json()["dependency"]["id"]

    response = client.delete(
        f"/dependencies/{dependency_id}"
    )

    assert response.status_code == 200
    assert response.json()["deleted_dependency"]["id"] == dependency_id

    list_response = client.get("/dependencies/")

    assert list_response.json()["total_dependencies"] == 0



def test_update_nonexistent_dependency(client):

    response = client.put(
        "/dependencies/9999",
        json={
            "service": "payment-service",
            "depends_on": "database-service"
        }
    )

    assert response.status_code == 404


def test_delete_nonexistent_dependency(client):

    response = client.delete("/dependencies/9999")

    assert response.status_code == 404
def test_no_circular_dependencies(client):

    response = client.get("/dependencies/cycles")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "ANALYSIS_COMPLETED"
    assert data["total_cycles"] == 0
    assert data["circular_dependencies"] == []


def test_detect_circular_dependencies(client):

    dependencies = [
        {
            "service": "service-a",
            "depends_on": "service-b"
        },
        {
            "service": "service-b",
            "depends_on": "service-c"
        },
        {
            "service": "service-c",
            "depends_on": "service-a"
        }
    ]

    for dependency in dependencies:
        response = client.post(
            "/dependencies/",
            json=dependency
        )
        assert response.status_code == 201

    response = client.get("/dependencies/cycles")

    assert response.status_code == 200

    data = response.json()

    assert data["total_cycles"] == 1

    assert data["circular_dependencies"] == [[
        "service-a",
        "service-b",
        "service-c"
    ]]


def test_detect_multiple_circular_dependencies(client):

    dependencies = [
        {"service": "cycle-a", "depends_on": "cycle-b"},
        {"service": "cycle-b", "depends_on": "cycle-a"},
        {"service": "cycle-x", "depends_on": "cycle-y"},
        {"service": "cycle-y", "depends_on": "cycle-z"},
        {"service": "cycle-z", "depends_on": "cycle-x"}
    ]

    for dependency in dependencies:
        response = client.post(
            "/dependencies/",
            json=dependency
        )
        assert response.status_code == 201

    response = client.get("/dependencies/cycles")

    assert response.status_code == 200

    data = response.json()

    assert data["total_cycles"] == 2

    assert data["circular_dependencies"] == [
        ["cycle-a", "cycle-b"],
        ["cycle-x", "cycle-y", "cycle-z"]
    ]

def test_dependency_graph(client):

    dependencies = [
        {
            "service": "payment-service",
            "depends_on": "inventory-service"
        },
        {
            "service": "inventory-service",
            "depends_on": "database-service"
        },
        {
            "service": "auth-service",
            "depends_on": "identity-provider"
        },
        {
            "service": "notification-service",
            "depends_on": "message-broker"
        }
    ]

    for dependency in dependencies:
        response = client.post(
            "/dependencies/",
            json=dependency
        )
        assert response.status_code == 201

    response = client.get("/dependencies/graph")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "GRAPH_GENERATED"
    assert data["graph"]["total_nodes"] == 7
    assert data["graph"]["total_edges"] == 4

    assert {
        "source": "payment-service",
        "target": "inventory-service"
    } in data["graph"]["edges"]


def test_empty_dependency_graph(client):

    response = client.get("/dependencies/graph")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "GRAPH_GENERATED"
    assert data["graph"]["total_nodes"] == 0
    assert data["graph"]["total_edges"] == 0
    assert data["graph"]["nodes"] == []
    assert data["graph"]["edges"] == []
