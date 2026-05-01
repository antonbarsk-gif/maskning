from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class FindingStatus(str, Enum):
    PROPOSED = "PROPOSED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    MANUAL = "MANUAL"


class RedactionRect(BaseModel):
    page: int
    x0: float
    y0: float
    x1: float
    y1: float


class Finding(BaseModel):
    id: str
    document_id: str
    page: int
    text: str = ""
    category: str
    sensitivity: str = "MEDIUM"
    confidence: float = 0.0
    reason: str = ""
    recommended_action: str = "REVIEW"
    source: str = "rule"
    legal_basis_hint: str = ""
    requires_human_review: bool = True
    status: FindingStatus = FindingStatus.PROPOSED
    rects: list[RedactionRect] = Field(default_factory=list)


class FindingUpdate(BaseModel):
    status: FindingStatus | None = None
    category: str | None = None
    reason: str | None = None


class ManualFindingCreate(BaseModel):
    page: int
    rect: RedactionRect
    category: str = "OTHER"
    reason: str = "Manuell maskering"
    sensitivity: str = "HIGH"


class DocumentSummary(BaseModel):
    id: str
    filename: str
    status: str
    pages: int = 0
    warnings: list[str] = Field(default_factory=list)
    disclaimer: str


class ExportResult(BaseModel):
    export_path: str
    verification_passed: bool
    removed_terms_checked: int
    remaining_terms: list[str]
    audit_events: int


class PageText(BaseModel):
    page: int
    width: float
    height: float
    text: str
    words: list[dict[str, Any]]
