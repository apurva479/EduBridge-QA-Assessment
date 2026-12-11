from collections.abc import Mapping
from typing import TypeVar

from playwright.sync_api import APIRequestContext, APIResponse, Error
from pydantic import BaseModel, TypeAdapter

from utils.settings import Credentials

T = TypeVar("T")
Scalar = str | int | float | bool


class MoodleError(RuntimeError):
    def __init__(self, operation: str, code: str, status: int = 200):
        self.code, self.status = code, status
        hint = (
            " Check service configuration or an hourly sandbox reset."
            if code == "invalidtoken"
            else ""
        )
        super().__init__(f"{operation}: {code} (HTTP {status}).{hint}")


class Token(BaseModel):
    token: str


class Moodle:
    def __init__(self, request: APIRequestContext, token: str = ""):
        self.request, self.token = request, token

    def _post(self, path: str, operation: str, form: dict[str, Scalar]) -> object:
        try:
            response: APIResponse = self.request.post(path, form=form, timeout=20_000)
        except Error:
            raise MoodleError(operation, "transport", 0) from None
        try:
            if not response.ok:
                raise MoodleError(operation, "http_error", response.status)
            try:
                payload: object = response.json()
            except ValueError:
                raise MoodleError(operation, "non_json", response.status) from None
            if isinstance(payload, dict) and (
                {"exception", "errorcode", "error"} & payload.keys()
            ):
                raise MoodleError(
                    operation,
                    str(payload.get("errorcode", "moodle_error")),
                    response.status,
                )
            return payload
        finally:
            response.dispose()

    def authenticate(self, credentials: Credentials, service: str) -> str:
        result = self._post(
            "/login/token.php",
            "token",
            {
                "username": credentials.username,
                "password": credentials.password,
                "service": service,
            },
        )
        return Token.model_validate(result).token

    def call(
        self,
        operation: str,
        schema: TypeAdapter[T],
        params: Mapping[str, Scalar] | None = None,
    ) -> T:
        form: dict[str, Scalar] = dict(params or {})
        form.update(wstoken=self.token, wsfunction=operation, moodlewsrestformat="json")
        return schema.validate_python(
            self._post("/webservice/rest/server.php", operation, form)
        )
