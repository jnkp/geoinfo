"""Pydantic schemas for PDF export API.

This module provides Pydantic models for PDF export functionality:
- PDFExportRequest: Schema for requesting PDF generation with visualization data
- PDFExportResponse: Schema for PDF generation response with download information

The PDF export feature allows users to generate professional reports from analysis
views, including charts, maps, data summaries, and filter metadata.
"""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class PDFExportRequest(BaseModel):
    """Schema for PDF export request.

    Contains all data needed to generate a professional PDF report including
    visualization images, statistical data, filter context, and formatting options.
    """

    title: str = Field(
        ...,
        description="Report title displayed in the PDF header",
        min_length=1,
        max_length=200,
    )
    orientation: str = Field(
        "landscape",
        description="Page orientation: 'landscape' or 'portrait'",
        pattern="^(landscape|portrait)$",
    )
    dataset_name: Optional[str] = Field(
        None,
        description="Name of the dataset being analyzed",
        max_length=500,
    )
    filters: dict[str, Any] = Field(
        default_factory=dict,
        description="Applied filter metadata (year range, region, industry, etc.)",
    )
    chart_image: Optional[str] = Field(
        None,
        description="Base64-encoded chart image from frontend visualization",
    )
    map_image: Optional[str] = Field(
        None,
        description="Base64-encoded map image from frontend visualization",
    )
    statistics_summary: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Data summary table rows with column headers and values",
    )
    custom_header: Optional[str] = Field(
        None,
        description="Optional custom header text for institutional branding",
        max_length=500,
    )


class PDFExportResponse(BaseModel):
    """Schema for PDF export response.

    Returns information about the generated PDF including file data or download URL,
    file size, and generation metadata.
    """

    pdf_data: str = Field(
        ...,
        description="Base64-encoded PDF file data for immediate download",
    )
    file_size_bytes: int = Field(
        ...,
        description="Size of the generated PDF file in bytes",
        ge=0,
    )
    filename: str = Field(
        ...,
        description="Suggested filename for the PDF download",
        min_length=1,
    )
    generated_at: datetime = Field(
        ...,
        description="Timestamp when the PDF was generated",
    )
    generation_time_ms: Optional[int] = Field(
        None,
        description="Time taken to generate the PDF in milliseconds",
        ge=0,
    )
