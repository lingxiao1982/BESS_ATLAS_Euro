"""通用工具：响应封装、错误模型、枚举与分级。

统一 API_SPEC §2 的 ``{data, meta}`` 成功封装与 ``{error}`` 错误封装。
"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

# --------------------------------------------------------------------------- #
# 枚举（与 API_SPEC §15–17 对齐）
# --------------------------------------------------------------------------- #

PIPELINE_STAGES: tuple[str, ...] = (
    "Screening",
    "Land Contact",
    "Grid Pre-check",
    "Permitting",
    "Financial Model",
    "IC Review",
    "SPA / Acquisition",
    "EPC Tender",
    "Financing",
    "Ready-to-build",
    "COD",
)

RISK_LEVELS: tuple[str, ...] = ("low", "medium", "high", "unknown")
SCORE_CLASSES: tuple[str, ...] = ("A", "B", "C", "D", "E")
LAND_USES: tuple[str, ...] = ("industrial", "agricultural", "brownfield", "mixed")
DATA_SOURCE_TYPES: tuple[str, ...] = ("real", "estimated", "mock", "user_uploaded")


def score_to_class(score: float) -> str:
    """按 API_SPEC §17 将 0–100 分映射到 A–E 等级。"""
    if score >= 80:
        return "A"
    if score >= 65:
        return "B"
    if score >= 50:
        return "C"
    if score >= 35:
        return "D"
    return "E"


def risk_from_score(score: float) -> str:
    """分数越高风险越低：>=70 low，>=45 medium，否则 high。"""
    if score >= 70:
        return "low"
    if score >= 45:
        return "medium"
    return "high"


# --------------------------------------------------------------------------- #
# 响应封装
# --------------------------------------------------------------------------- #


def ok(data: Any, meta: dict | None = None) -> dict:
    """成功响应封装。``meta`` 为 None 时不输出该字段。"""
    body: dict[str, Any] = {"data": data}
    if meta is not None:
        body["meta"] = meta
    return body


class ApiError(HTTPException):
    """统一业务错误，渲染为 ``{error: {code, message, details}}``。"""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: dict | None = None,
    ) -> None:
        super().__init__(status_code=status_code, detail=message)
        self.code = code
        self.message = message
        self.details = details or {}


def not_found(resource: str, identifier: str) -> ApiError:
    return ApiError(
        status.HTTP_404_NOT_FOUND,
        "NOT_FOUND",
        f"{resource} '{identifier}' not found",
        {"resource": resource, "id": identifier},
    )


def bad_request(message: str, details: dict | None = None) -> ApiError:
    return ApiError(status.HTTP_400_BAD_REQUEST, "BAD_REQUEST", message, details)


def unauthorized(message: str = "Authentication required") -> ApiError:
    return ApiError(status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED", message)


def forbidden(message: str = "Insufficient permissions") -> ApiError:
    return ApiError(status.HTTP_403_FORBIDDEN, "FORBIDDEN", message)
