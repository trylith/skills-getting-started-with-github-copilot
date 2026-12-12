from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src import app as app_module


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(app_module, "activities", deepcopy(app_module.activities))
    return TestClient(app_module.app)


def test_root_redirects_to_static_index(client: TestClient) -> None:
    # 準備
    expected_location = "/static/index.html"

    # 実行
    response = client.get("/", follow_redirects=False)

    # 検証
    assert response.status_code == 307
    assert response.headers["location"] == expected_location


def test_get_activities_returns_activity_details(client: TestClient) -> None:
    # 準備
    expected_activity = "Chess Club"

    # 実行
    response = client.get("/activities")

    # 検証
    assert response.status_code == 200
    assert expected_activity in response.json()
    activity = response.json()[expected_activity]
    assert set(activity) == {"description", "schedule", "max_participants", "participants"}
    assert activity["participants"] == [
        "michael@mergington.edu",
        "daniel@mergington.edu",
    ]


def test_signup_adds_participant(client: TestClient) -> None:
    # 準備
    activity_name = "Chess Club"
    email = "new.student@mergington.edu"

    # 実行
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # 検証
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for {activity_name}"}
    assert email in app_module.activities[activity_name]["participants"]


def test_signup_rejects_duplicate_participant(client: TestClient) -> None:
    # 準備
    activity_name = "Chess Club"
    email = app_module.activities[activity_name]["participants"][0]
    original_count = len(app_module.activities[activity_name]["participants"])

    # 実行
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # 検証
    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"
    assert len(app_module.activities[activity_name]["participants"]) == original_count


def test_signup_returns_not_found_for_unknown_activity(client: TestClient) -> None:
    # 準備
    activity_name = "Unknown Activity"

    # 実行
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": "student@mergington.edu"},
    )

    # 検証
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_cancel_signup_removes_participant(client: TestClient) -> None:
    # 準備
    activity_name = "Chess Club"
    email = app_module.activities[activity_name]["participants"][0]

    # 実行
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # 検証
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Cancelled {email}'s signup for {activity_name}"
    }
    assert email not in app_module.activities[activity_name]["participants"]


def test_cancel_signup_returns_not_found_for_unregistered_participant(
    client: TestClient,
) -> None:
    # 準備
    activity_name = "Chess Club"
    email = "not.registered@mergington.edu"

    # 実行
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # 検証
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"
    assert email not in app_module.activities[activity_name]["participants"]


def test_cancel_signup_returns_not_found_for_unknown_activity(
    client: TestClient,
) -> None:
    # 準備
    activity_name = "Unknown Activity"

    # 実行
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": "student@mergington.edu"},
    )

    # 検証
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"
