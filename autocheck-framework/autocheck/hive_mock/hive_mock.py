from dotenv import find_dotenv, load_dotenv
from fastapi import FastAPI
import json
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    get_assignment_response_path: Path | None = None
    get_exercise_response_path: Path | None = None
    get_exercise_fields_response_path: Path | None = None


load_dotenv(dotenv_path=find_dotenv(usecwd=True))
settings = Settings()


app = FastAPI()


@app.post("/api/core/token/")
def fake_token() -> dict[str, str]:
    return {"access": "abcabc"}


@app.get("/api/auth/session")
def start_session() -> None:
    return None


@app.get("/api/core/assignments/{assignment_id}")
def get_assignment(assignment_id: int) -> dict[str, str | int]:
    value: dict[str, str | int] = {"id": assignment_id, "description": "", "exercise": 1}

    if settings.get_assignment_response_path is not None:
        response_override = settings.get_assignment_response_path.read_text(encoding='utf-8')
        value.update(json.loads(response_override))

    return value


# Old hive versions use exercise for some things while new ones only use exercises
@app.get("/api/core/course/exercises/{exercise_id}")
@app.get("/api/core/course/exercise/{exercise_id}")
def get_exercise(exercise_id: int) -> dict[str, str | bytes | int | dict]:
    value: dict[str, str | int] = {
        "id": exercise_id,
        "name": "פס לבן".encode(encoding="utf-8"),
        "parent_module_name": "כחול לבן".encode(encoding="utf-8"),
        "parent_subject_symbol": "A",
        "parent_subject_name": "Apple",
        "on_creation_data": {},
    }

    if settings.get_exercise_response_path is not None:
        response_override = settings.get_exercise_response_path.read_text(encoding='utf-8')
        value.update(json.loads(response_override))

    return value


@app.get("/api/core/course/exercises/{exercise_id}/fields/")
@app.get("/api/core/course/exercise/{exercise_id}/fields/")
def get_exercise_fields(exercise_id: int) -> list[dict[str, str | int | bool]]:
    if settings.get_exercise_fields_response_path is not None:
        response_override = settings.get_exercise_fields_response_path.read_text(encoding='utf-8')
        return json.loads(response_override)

    return [{"id": 1, "name": "Comment", "has_value": True, "type": "text"}]
