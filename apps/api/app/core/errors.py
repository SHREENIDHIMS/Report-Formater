"""One error shape for every response (docs/09-api-contract.md §1)."""

import logging
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

logger = logging.getLogger("app")


class ApiError(Exception):
    def __init__(
        self, status_code: int, code: str, message: str, details: list[str] | None = None
    ) -> None:
        super().__init__(code)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = [{"code": detail} for detail in details or []]


def not_found() -> ApiError:
    # Used for missing and inaccessible records alike, so IDs cannot be probed.
    return ApiError(404, "NOT_FOUND", "The requested resource was not found.")


def _error(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, str]] | None = None,
) -> JSONResponse:
    request_id = getattr(request.state, "request_id", "")
    headers = {"X-Request-ID": request_id}
    if status_code == 401:
        headers["WWW-Authenticate"] = "Bearer"
    return JSONResponse(
        {
            "error": {
                "code": code,
                "message": message,
                "request_id": request_id,
                "details": details or [],
            }
        },
        status_code=status_code,
        headers=headers,
    )


def error_response(request: Request, error: ApiError) -> JSONResponse:
    """For routes that must commit state while still answering with an error."""
    return _error(request, error.status_code, error.code, error.message, error.details)


def install_error_handling(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        # Always generated here; a client-supplied ID is never trusted into logs.
        request.state.request_id = f"req_{uuid.uuid4().hex}"
        try:
            response = await call_next(request)
        except Exception as error:
            # Type only: exception text can contain student data.
            logger.error(
                "unhandled error request_id=%s type=%s",
                request.state.request_id,
                type(error).__name__,
            )
            return _error(request, 500, "INTERNAL_ERROR", "Something went wrong.")
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    @app.exception_handler(ApiError)
    async def api_error(request: Request, error: ApiError) -> JSONResponse:
        return error_response(request, error)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
        # Field locations and error types only; submitted values are never echoed.
        details = [
            {"code": str(item["type"]), "field": ".".join(str(part) for part in item["loc"])}
            for item in error.errors()
        ]
        return _error(request, 422, "VALIDATION_ERROR", "The request is not valid.", details)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException) -> JSONResponse:
        code = "NOT_FOUND" if error.status_code == 404 else "REQUEST_REJECTED"
        return _error(request, error.status_code, code, "The request could not be completed.")
