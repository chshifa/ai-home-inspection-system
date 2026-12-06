from __future__ import annotations
import enum
from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, Enum, Integer, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base

def utcnow(): return datetime.now(timezone.utc)

class InspectionStatus(str, enum.Enum):
    draft = "draft"
    pending = "pending"
    analyzing = "analyzing"
    completed = "completed"
    partially_completed = "partially_completed"
    failed = "failed"

class Inspection(Base):
    __tablename__ = "inspections"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    property_type: Mapped[str] = mapped_column(String(100), nullable=False, default="Residential")
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[InspectionStatus] = mapped_column(Enum(InspectionStatus), default=InspectionStatus.draft, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    images: Mapped[list["InspectionImage"]] = relationship(back_populates="inspection", cascade="all, delete-orphan", order_by="InspectionImage.id")

class InspectionImage(Base):
    __tablename__ = "inspection_images"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    inspection_id: Mapped[int] = mapped_column(ForeignKey("inspections.id", ondelete="CASCADE"), nullable=False, index=True)
    stored_path: Mapped[str] = mapped_column(String(512), nullable=False)  # relative to backend/uploads
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_format: Mapped[str] = mapped_column(String(20), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    area: Mapped[str] = mapped_column(String(120), nullable=False, default="General", index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    inspection: Mapped["Inspection"] = relationship(back_populates="images")
    analysis: Mapped["ImageAnalysis | None"] = relationship(back_populates="image", uselist=False, cascade="all, delete-orphan")

class AnalysisStatus(str, enum.Enum):
    pending = "pending"
    completed = "completed"
    failed = "failed"

class ImageAnalysis(Base):
    __tablename__ = "image_analyses"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    image_id: Mapped[int] = mapped_column(ForeignKey("inspection_images.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    status: Mapped[AnalysisStatus] = mapped_column(Enum(AnalysisStatus), default=AnalysisStatus.pending, index=True)
    area_identified: Mapped[str | None] = mapped_column(String(120), nullable=True)
    visible_features: Mapped[str | None] = mapped_column(Text, nullable=True)
    inferred_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    limitations: Mapped[list] = mapped_column(JSON, default=list)
    positive_observations: Mapped[list] = mapped_column(JSON, default=list)
    additional_inspection_needed: Mapped[list] = mapped_column(JSON, default=list)
    overall_assessment: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    model_used: Mapped[str | None] = mapped_column(String(100), nullable=True)
    analyzed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    image: Mapped["InspectionImage"] = relationship(back_populates="analysis")
    issues: Mapped[list["Issue"]] = relationship(back_populates="analysis", cascade="all, delete-orphan", order_by="Issue.id")

class Issue(Base):
    __tablename__ = "issues"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    analysis_id: Mapped[int] = mapped_column(ForeignKey("image_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    issue_name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(120), default="Other", index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    approximate_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    visual_evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(String(30), default="Undetermined")
    severity_basis: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[str] = mapped_column(String(30), default="Undetermined")
    recommended_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    reference_sections: Mapped[list] = mapped_column(JSON, default=list)
    analysis: Mapped["ImageAnalysis"] = relationship(back_populates="issues")

class ReferenceDocument(Base):
    __tablename__ = "reference_documents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), default="application/pdf")
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default="pending", index=True)  # pending|processing|ready|failed
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    chunks: Mapped[list["ReferenceChunk"]] = relationship(back_populates="document", cascade="all, delete-orphan")

class ReferenceChunk(Base):
    __tablename__ = "reference_chunks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("reference_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    chapter: Mapped[str | None] = mapped_column(String(255), nullable=True)
    section: Mapped[str | None] = mapped_column(String(255), nullable=True)
    chunk_index: Mapped[int] = mapped_column(Integer, default=0)
    document: Mapped["ReferenceDocument"] = relationship(back_populates="chunks")
