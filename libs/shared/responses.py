"""Standard API response utilities.

Provides consistent response formatting, pagination helpers,
and response envelope construction following the API Design
Specification (Section 9: Request/Response Standards).
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ResponseMeta:
    """Standard response metadata."""

    request_id: str = ""
    correlation_id: str = ""
    timestamp: float = field(default_factory=time.time)


@dataclass
class PaginationMeta:
    """Pagination metadata for list responses."""

    page: int = 1
    page_size: int = 20
    total_items: int = 0
    total_pages: int = 0
    has_next: bool = False
    has_previous: bool = False

    @classmethod
    def create(
        cls,
        page: int,
        page_size: int,
        total_items: int,
    ) -> PaginationMeta:
        total_pages = (total_items + page_size - 1) // page_size if total_items > 0 else 0
        return cls(
            page=page,
            page_size=page_size,
            total_items=total_items,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        )


def success_response(
    data: Any,
    meta: ResponseMeta | None = None,
) -> dict[str, Any]:
    """Create a standard success response envelope.

    Args:
        data: Response data (dict, list, or model instance).
        meta: Optional response metadata.

    Returns:
        Standardized response dict.
    """
    result: dict[str, Any] = {}
    if hasattr(data, "model_dump"):
        result["data"] = data.model_dump()
    elif isinstance(data, list):
        result["data"] = [
            item.model_dump() if hasattr(item, "model_dump") else item
            for item in data
        ]
    else:
        result["data"] = data

    if meta:
        result["meta"] = {
            "requestId": meta.request_id,
            "correlationId": meta.correlation_id,
            "timestamp": meta.timestamp,
        }
    else:
        result["meta"] = {"timestamp": time.time()}

    return result


def paginated_response(
    data: list[Any],
    pagination: PaginationMeta,
    meta: ResponseMeta | None = None,
) -> dict[str, Any]:
    """Create a paginated success response.

    Args:
        data: List of response items.
        pagination: Pagination metadata.
        meta: Optional response metadata.

    Returns:
        Standardized paginated response dict.
    """
    items = []
    for item in data:
        if hasattr(item, "model_dump"):
            items.append(item.model_dump())
        else:
            items.append(item)

    result: dict[str, Any] = {
        "data": items,
        "pagination": asdict(pagination),
    }

    if meta:
        result["meta"] = {
            "requestId": meta.request_id,
            "correlationId": meta.correlation_id,
            "timestamp": meta.timestamp,
        }

    return result


def error_response(
    code: str,
    message: str,
    status: int = 500,
    correlation_id: str = "",
    errors: list[dict[str, Any]] | None = None,
    details: str | None = None,
) -> dict[str, Any]:
    """Create a standard error response.

    Args:
        code: Error code (e.g., 'VALIDATION_ERROR').
        message: Human-readable error message.
        status: HTTP status code.
        correlation_id: Request correlation ID.
        errors: Optional list of field-level errors.
        details: Optional technical details.

    Returns:
        Standardized error response dict.
    """
    error: dict[str, Any] = {
        "code": code,
        "message": message,
        "status": status,
        "correlationId": correlation_id,
    }
    if details:
        error["details"] = details
    if errors:
        error["errors"] = errors

    return {"error": error}
