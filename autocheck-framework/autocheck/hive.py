from http import HTTPStatus
import httpx
from fastapi.testclient import TestClient

import urllib3
from pydantic import HttpUrl
from urllib3.exceptions import InsecureRequestWarning
import urllib.parse

from autocheck.assignment import Assignment
from autocheck.exercise import Exercise, ExerciseField
from autocheck.hive_mock import hive_mock
from autocheck.settings import settings

urllib3.disable_warnings(InsecureRequestWarning)


class HiveClient:
    def __init__(self, url: HttpUrl) -> None:
        self.host = f"{url.scheme}://{url.host}:{url.port}"
        self.client = TestClient(hive_mock.app) if settings.setup_hive_mock else httpx.Client(base_url=self.host, verify=False)
        if not url.username or not url.password:
            raise ValueError(
                "Please specify Hive's autocheck API credentials (e.g. https://<user>:<password>@<host>)",
            )
        self.token = self.login(url.username, urllib.parse.unquote(url.password))
        self.client.headers = httpx.Headers({"Authorization": f"Bearer {self.token}"})

    def login(self, username: str, password: str) -> str:
        cred: dict[str, str] = {"username": username, "password": password}
        response = self.client.get("/api/auth/session")
        if response.status_code != HTTPStatus.OK:
            raise RuntimeError("Failed to login to hive!")

        response = self.client.post("/api/core/token/", json=cred)
        if response.status_code != HTTPStatus.OK:
            raise RuntimeError("Failed to get token!")

        return str(response.json()["access"])

    def get_assignment_by_id(self, assignment_id: int) -> Assignment:
        response = self.client.get(f"/api/core/assignments/{assignment_id}/")
        response.raise_for_status()
        return Assignment.model_validate(response.json())

    def retrieve_exercise_fields_by_id(self, exercise_id: int) -> list[ExerciseField]:
        response = self.client.get(f"/api/core/course/exercises/{exercise_id}/fields/")
        response.raise_for_status()
        fields = response.json()
        return [ExerciseField.model_validate(field) for field in fields]

    def get_exercise_by_id(self, exercise_id: int) -> Exercise:
        response = self.client.get(f"/api/core/course/exercises/{exercise_id}/")
        response.raise_for_status()
        exercise_json = response.json()
        exercise_json["fields"] = self.retrieve_exercise_fields_by_id(exercise_id)
        return Exercise.model_validate(exercise_json)

    def get_exercise_by_assignment_id(self, assignment_id: int) -> Exercise:
        assignment = self.get_assignment_by_id(assignment_id)
        return self.get_exercise_by_id(assignment.exercise)
