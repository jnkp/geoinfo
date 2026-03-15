"""API routes for PDF export functionality.

This module provides FastAPI routes for generating PDF reports:
- POST /api/export/pdf: Generate a PDF report from analysis data

The export endpoint accepts visualization data, filter metadata, and statistical
summaries, then generates a professional PDF report using the PDFGenerator service.
"""

import base64
import logging
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import Response

from api.schemas import PDFExportRequest, PDFExportResponse
from services.pdf_generator import (
    PDFDataSummary,
    PDFGenerationError,
    PDFGenerator,
    PDFReportMetadata,
    PDFSizeExceededError,
    PDFVisualization,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/pdf",
    response_model=PDFExportResponse,
    summary="Generate PDF report",
    description="Generate a professional PDF report from the current analysis view with charts, maps, and metadata.",
    responses={
        400: {"description": "Invalid request data"},
        500: {"description": "PDF generation failed"},
        507: {"description": "Generated PDF exceeds size limit"},
    },
)
async def export_pdf(
    request: PDFExportRequest,
) -> PDFExportResponse:
    """Generate a PDF report from analysis data.

    Accepts visualization data (charts/maps), applied filters, and statistical summaries,
    then generates a professional PDF report with:
    - Custom header with dataset metadata
    - Chart or map visualization
    - Data summary table
    - Applied filter information
    - Generation timestamp

    Args:
        request: PDF export request with visualization data and metadata

    Returns:
        PDFExportResponse with base64-encoded PDF data and metadata

    Raises:
        HTTPException: 400 if request data is invalid
        HTTPException: 507 if generated PDF exceeds 5MB size limit
        HTTPException: 500 if PDF generation fails
    """
    generation_start = datetime.utcnow()

    try:
        # Build metadata
        metadata = PDFReportMetadata(
            title=request.title,
            dataset_name=request.dataset_name or "Statistics Analysis",
            filters=request.filters,
            generated_at=generation_start,
            custom_header=request.custom_header,
        )

        # Build visualizations list
        visualizations = []

        # Add chart image if provided
        if request.chart_image:
            try:
                # Decode base64 image
                chart_bytes = base64.b64decode(request.chart_image)
                visualizations.append(
                    PDFVisualization(
                        image_bytes=chart_bytes,
                        caption="Chart Visualization",
                    )
                )
            except Exception as e:
                logger.warning("Failed to decode chart image: %s", e)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid chart image data: {e}",
                ) from e

        # Add map image if provided
        if request.map_image:
            try:
                # Decode base64 image
                map_bytes = base64.b64decode(request.map_image)
                visualizations.append(
                    PDFVisualization(
                        image_bytes=map_bytes,
                        caption="Map Visualization",
                    )
                )
            except Exception as e:
                logger.warning("Failed to decode map image: %s", e)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid map image data: {e}",
                ) from e

        # Build data summary if provided
        data_summary = None
        if request.statistics_summary:
            try:
                # Extract headers from first row if available
                if request.statistics_summary and len(request.statistics_summary) > 0:
                    first_row = request.statistics_summary[0]
                    headers = list(first_row.keys())

                    # Build rows from dictionaries
                    rows = []
                    for row_dict in request.statistics_summary:
                        rows.append([str(row_dict.get(h, "")) for h in headers])

                    data_summary = PDFDataSummary(
                        headers=headers,
                        rows=rows,
                        title="Data Summary",
                    )
            except Exception as e:
                logger.warning("Failed to build data summary: %s", e)
                # Continue without data summary rather than failing

        # Generate PDF
        generator = PDFGenerator()
        pdf_bytes = generator.generate_report(
            metadata=metadata,
            orientation=request.orientation,
            visualizations=visualizations if visualizations else None,
            data_summary=data_summary,
        )

        # Calculate generation time
        generation_end = datetime.utcnow()
        generation_time_ms = int((generation_end - generation_start).total_seconds() * 1000)

        # Encode PDF as base64
        pdf_base64 = base64.b64encode(pdf_bytes).decode("utf-8")

        # Generate filename
        timestamp_str = generation_start.strftime("%Y%m%d_%H%M%S")
        title_slug = "".join(c if c.isalnum() else "_" for c in request.title[:50])
        filename = f"{title_slug}_{timestamp_str}.pdf"

        logger.info(
            "Generated PDF report: %s (%d bytes, %dms)",
            filename,
            len(pdf_bytes),
            generation_time_ms,
        )

        return PDFExportResponse(
            pdf_data=pdf_base64,
            file_size_bytes=len(pdf_bytes),
            filename=filename,
            generated_at=generation_start,
            generation_time_ms=generation_time_ms,
        )

    except PDFSizeExceededError as e:
        logger.error("PDF size limit exceeded: %s", e)
        raise HTTPException(
            status_code=status.HTTP_507_INSUFFICIENT_STORAGE,
            detail=f"Generated PDF size ({e.size_mb:.2f}MB) exceeds {e.limit_mb}MB limit. "
            "Try reducing the data summary size or image quality.",
        ) from e

    except PDFGenerationError as e:
        logger.error("PDF generation failed: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate PDF report: {e.message}",
        ) from e

    except HTTPException:
        # Re-raise HTTP exceptions
        raise

    except Exception as e:
        logger.exception("Unexpected error during PDF export: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error during PDF generation: {str(e)}",
        ) from e
