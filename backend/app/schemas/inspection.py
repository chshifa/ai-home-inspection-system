from __future__ import annotations
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, ConfigDict

class InspectionCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    property_type: str = Field(default="Residential", max_length=100)
    location: str | None = Field(default=None, max_length=255)
    description: str | None = None
    notes: str | None = None

class IssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int; issue_name: str; category: str; description: str
    approximate_location: str | None = None; visual_evidence: str | None = None
    severity: str; severity_basis: str | None = None; confidence: str
    recommended_action: str | None = None; reference_sections: list[Any] = []

class AnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int; image_id: int; status: str
    area_identified: str | None = None; overall_description: str | None = None
    image_quality: str | None = None; limitations: list[Any] = []
    positive_observations: list[Any] = []; additional_inspection_needed: list[Any] = []
    overall_assessment: str | None = None; error_message: str | None = None
    model_used: str | None = None; analyzed_at: datetime | None = None
    issues: list[IssueOut] = []

class ImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int; inspection_id: int; original_filename: str; mime_type: str; file_format: str
    file_size: int = 0; width: int | None = None; height: int | None = None
    area: str; notes: str | None = None; created_at: datetime | None = None
    file_url: str = ""
    analysis: AnalysisOut | None = None

class InspectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int; title: str; property_type: str; location: str | None = None
    description: str | None = None; notes: str | None = None; status: str
    created_at: datetime | None = None; updated_at: datetime | None = None
    image_count: int = 0
    images: list[ImageOut] = []

class InspectionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int; title: str; property_type: str; location: str | None = None
    status: str; created_at: datetime | None = None
    image_count: int = 0; issue_count: int = 0; analyzed_count: int = 0
    cover_image_id: int | None = None

class ReferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int; name: str; mime_type: str = "application/pdf"; file_size: int = 0
    status: str; chunk_count: int = 0; error_message: str | None = None
    created_at: datetime | None = None

class DashboardStats(BaseModel):
    total_inspections: int; completed: int; partially_completed: int; failed: int
    total_photographs: int; total_issues: int; high_severity_issues: int
    references_ready: int; reference_chunks: int
    activity: list[dict[str, Any]] = []
    recent: list[InspectionSummary] = []

class AnalyzeResult(BaseModel):
    inspection_id: int; status: str; analyzed: int; failed: int
    skipped: int = 0; total: int
    message: str = ""
    failures: list[dict[str, Any]] = []
