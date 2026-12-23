import socket

from fastapi.testclient import TestClient
from pydantic import SecretStr

from quest_board.config import ApiDatabaseSettings
from quest_board.main import create_app


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def settings_for_port(port: int) -> ApiDatabaseSettings:
    return ApiDatabaseSettings(port=port, api_password=SecretStr("unused"))


def test_health_reports_unreachable_database() -> None:
    # A port that was free a moment ago: nobody listens, connections are refused.
    with socket.create_server(("127.0.0.1", 0)) as server:
        settings = settings_for_port(server.getsockname()[1])

    with TestClient(create_app(settings)) as client:
        response = client.get("/api/health")

    assert response.status_code == 503
    assert response.json() == {"detail": "health.database_unavailable"}


def test_health_does_not_wait_for_a_hanging_database() -> None:
    # Accepts connections but never answers.
    with socket.create_server(("127.0.0.1", 0)) as silent:
        settings = settings_for_port(silent.getsockname()[1])

        with TestClient(create_app(settings)) as client:
            response = client.get("/api/health")

    assert response.status_code == 503
