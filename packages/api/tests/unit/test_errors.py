import json
import logging

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel

from equicast_api import _errors as errors
from equicast_api._errors import _PROBLEM_JSON, problem, register_error_handlers


def body_of(response: object) -> dict[str, object]:
    return json.loads(response.body)  # type: ignore[attr-defined, no-any-return]


# --- problem ------------------------------------------------------------------------------------


def test_the_media_type() -> None:
    assert _PROBLEM_JSON == "application/problem+json"


def test_a_problem_has_a_type_title_and_status() -> None:
    response = problem(404)
    assert response.status_code == 404
    assert body_of(response) == {"type": "about:blank", "title": "Not Found", "status": 404}


@pytest.mark.parametrize(
    ("status", "title"),
    [
        (400, "Bad Request"),
        (401, "Unauthorized"),
        (413, "Content Too Large"),
        (422, "Unprocessable Content"),
        (500, "Internal Server Error"),
        (503, "Service Unavailable"),
    ],
)
def test_the_title_is_the_standard_phrase(status: int, title: str) -> None:
    assert body_of(problem(status))["title"] == title


def test_a_detail_is_added_when_given() -> None:
    assert body_of(problem(400, "Bad input."))["detail"] == "Bad input."


@pytest.mark.parametrize("detail", [None, ""])
def test_no_detail_is_left_out(detail: str | None) -> None:
    assert "detail" not in body_of(problem(400, detail))


def test_extra_fields_are_added() -> None:
    body = body_of(problem(422, "x", errors=[{"loc": ["body"]}], instance="/a"))
    assert body["errors"] == [{"loc": ["body"]}]
    assert body["instance"] == "/a"


def test_headers_are_passed_on() -> None:
    response = problem(401, "no", headers={"WWW-Authenticate": "ApiKey"})
    assert response.headers["www-authenticate"] == "ApiKey"


def test_the_response_is_problem_json() -> None:
    assert problem(404).headers["content-type"].startswith(_PROBLEM_JSON)


def test_an_unknown_status_code_is_refused() -> None:
    with pytest.raises(ValueError, match="is not a valid HTTPStatus"):
        problem(799)


# --- the handlers -------------------------------------------------------------------------------


class Item(BaseModel):
    name: str
    count: int


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/missing")
    def missing() -> None:
        raise HTTPException(404, "No such thing.")

    @app.get("/locked")
    def locked() -> None:
        raise HTTPException(401, "Sign in.", headers={"WWW-Authenticate": "ApiKey"})

    @app.post("/items")
    def create(item: Item) -> Item:
        return item

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("secret detail")

    return TestClient(app, raise_server_exceptions=False)


def test_an_http_error_becomes_a_problem(client: TestClient) -> None:
    response = client.get("/missing")
    assert response.status_code == 404
    assert response.headers["content-type"].startswith(_PROBLEM_JSON)
    assert response.json() == {
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
        "detail": "No such thing.",
    }


def test_the_headers_of_an_http_error_are_kept(client: TestClient) -> None:
    response = client.get("/locked")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "ApiKey"


def test_an_unknown_route_is_a_problem_too(client: TestClient) -> None:
    response = client.get("/nowhere")
    assert response.status_code == 404
    assert response.json()["title"] == "Not Found"
    assert response.json()["detail"] == "Not Found"


def test_a_wrong_method_is_a_problem_too(client: TestClient) -> None:
    response = client.delete("/missing")
    assert response.status_code == 405
    assert response.headers["content-type"].startswith(_PROBLEM_JSON)


def test_a_validation_error_lists_what_is_wrong(client: TestClient) -> None:
    response = client.post("/items", json={"name": 5})
    assert response.status_code == 422
    body = response.json()
    assert body["title"] == "Unprocessable Content"
    assert body["detail"] == "Request validation failed."
    locations = {tuple(error["loc"]) for error in body["errors"]}
    assert ("body", "name") in locations
    assert ("body", "count") in locations


def test_a_validation_error_is_json_serializable_for_odd_input(client: TestClient) -> None:
    response = client.post(
        "/items", content=b"{not json", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json()["errors"]


def test_an_unexpected_error_is_a_plain_500(client: TestClient) -> None:
    response = client.get("/boom")
    assert response.status_code == 500
    assert response.json() == {
        "type": "about:blank",
        "title": "Internal Server Error",
        "status": 500,
    }
    assert "secret" not in response.text


def test_an_unexpected_error_is_logged_with_its_traceback(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.ERROR, logger="equicast.api"):
        client.get("/boom")
    [record] = [r for r in caplog.records if r.name == "equicast.api"]
    assert record.getMessage() == "Unhandled error on GET /boom"
    assert record.exc_info is not None
    assert "secret detail" in caplog.text


def test_the_logged_path_has_no_query_string(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.ERROR, logger="equicast.api"):
        client.get("/boom?token=abc123")
    assert "abc123" not in caplog.text.split("Traceback")[0]


def test_registering_adds_three_handlers() -> None:
    app = FastAPI()
    register_error_handlers(app)
    from fastapi.exceptions import RequestValidationError
    from starlette.exceptions import HTTPException as StarletteHTTPException

    assert StarletteHTTPException in app.exception_handlers
    assert RequestValidationError in app.exception_handlers
    assert Exception in app.exception_handlers


def test_the_logger_is_the_api_logger() -> None:
    assert errors.logger.name == "equicast.api"
