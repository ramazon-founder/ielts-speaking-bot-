"""FastAPI exception handlers.

Maps custom exceptions to proper HTTP responses following the
API Design Specification (Section 10: Error Handling Standards).
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from libs.shared.exceptions import AppError

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers on a FastAPI app.

    Args:
        app: FastAPI application instance.
    """

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        """Handle custom application errors."""
        correlation_id = getattr(request.state, "correlation_id", str(uuid.uuid4()))
        error_dict = exc.to_dict()
        error_dict["correlationId"] = correlation_id
        logger.warning(
            "Application error: %s",
            exc.error_code,
            extra={
                "error_code": exc.error_code,
                "status_code": exc.status_code,
                "correlation_id": correlation_id,
                "path": str(request.url.path),
            },
        )
        return JSONResponse(status_code=exc.status_code, content={"error": error_dict})

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Handle Pydantic/FastAPI validation errors."""
        correlation_id = getattr(request.state, "correlation_id", str(uuid.uuid4()))
        errors = []
        for err in exc.errors():
            field = ".".join(str(loc) for loc in err.get("loc", []))
            errors.append({
                "field": field,
                "message": err.get("msg", "Invalid value"),
                "code": "VALIDATION_ERROR",
                "value": err.get("input"),
            })
        logger.warning(
            "Validation error on %s %s: %d errors",
            request.method,
            request.url.path,
            len(errors),
            extra={"correlation_id": correlation_id},
        )
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Request body failed validation.",
                    "status": 422,
                    "correlationId": correlation_id,
                    "errors": errors,
                }
            },
        )

    @app.exception_handler(404)
    async def not_found_handler(request: Request, exc: Any) -> JSONResponse:
        """Handle 404 Not Found."""
        correlation_id = getattr(request.state, "correlation_id", str(uuid.uuid4()))
        return JSONResponse(
            status_code=404,
            content={
                "error": {
                    "code": "RESOURCE_NOT_FOUND",
                    "message": "The requested resource was not found.",
                    "status": 404,
                    "correlationId": correlation_id,
                }
            },
        )

    @app.exception_handler(405)
    async def method_not_allowed_handler(request: Request, exc: Any) -> JSONResponse:
        """Handle 405 Method Not Allowed."""
        correlation_id = getattr(request.state, "correlation_id", str(uuid.uuid4()))
        return JSONResponse(
            status_code=405,
            content={
                "error": {
                    "code": "METHOD_NOT_ALLOWED",
                    "message": f"Method {request.method} not allowed for this endpoint.",
                    "status": 405,
                    "correlationId": correlation_id,
                }
            },
        )

    @app.exception_handler(500)
    async def internal_error_handler(request: Request, exc: Any) -> JSONResponse:
        """Handle unhandled 500 errors."""
        correlation_id = getattr(request.state, "correlation_id", str(uuid.uuid4()))
        logger.error(
            "Unhandled error on %s %s: %s",
            request.method,
            request.url.path,
            str(exc),
            extra={"correlation_id": correlation_id},
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An unexpected error occurred.",
                    "status": 500,
                    "correlationId": correlation_id,
                }
            },
        )
