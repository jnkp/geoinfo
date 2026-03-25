"""PDF report generation service for statistical analysis export.

This module provides the PDFGenerator service that creates professional PDF reports
with charts, maps, metadata, and data summaries. It supports:
- Landscape and portrait orientation
- Custom headers with dataset metadata
- Chart and map visualization embedding
- Data summary tables with formatting
- Professional styling and layout

Usage:
    generator = PDFGenerator()
    pdf_bytes = generator.generate_report(
        title="Employment Statistics",
        dataset_name="Labour Force Survey",
        orientation="landscape",
        chart_image=chart_bytes,
        filters={"year": "2023", "region": "Helsinki"},
        data_summary=[...],
        timestamp=datetime.now()
    )
"""

import io
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal, Optional

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape, letter, portrait
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

logger = logging.getLogger(__name__)


@dataclass
class PDFGenerationError(Exception):
    """Base exception for PDF generation errors."""

    message: str
    details: Optional[str] = None

    def __str__(self) -> str:
        if self.details:
            return f"PDF generation error: {self.message} - {self.details}"
        return f"PDF generation error: {self.message}"


@dataclass
class PDFSizeExceededError(PDFGenerationError):
    """Raised when generated PDF exceeds size limit."""

    size_mb: float = 0.0
    limit_mb: float = 5.0


@dataclass
class PDFReportMetadata:
    """Metadata for a PDF report.

    Attributes:
        title: Report title
        dataset_name: Name of the dataset being reported
        filters: Applied filters as key-value pairs
        generated_at: Timestamp when report was generated
        generated_by: User or system that generated the report
        custom_header: Optional custom header text for branding
    """

    title: str
    dataset_name: str
    filters: dict[str, Any] = field(default_factory=dict)
    generated_at: datetime = field(default_factory=datetime.utcnow)
    generated_by: Optional[str] = None
    custom_header: Optional[str] = None


@dataclass
class PDFVisualization:
    """A visualization (chart or map) to include in the PDF.

    Attributes:
        image_bytes: Image data in PNG, JPEG, or other PIL-supported format
        caption: Optional caption for the visualization
        width_inches: Width in inches (None for auto-sizing)
        height_inches: Height in inches (None for auto-sizing)
    """

    image_bytes: bytes
    caption: Optional[str] = None
    width_inches: Optional[float] = None
    height_inches: Optional[float] = None


@dataclass
class PDFDataSummary:
    """Data summary table for the PDF report.

    Attributes:
        headers: List of column headers
        rows: List of data rows (each row is a list of values)
        title: Optional title for the table
    """

    headers: list[str]
    rows: list[list[Any]]
    title: Optional[str] = None


class PDFGenerator:
    """PDF report generator for statistical analysis export.

    This class handles the creation of professional PDF reports with:
    - Custom headers and footers with metadata
    - Chart and map visualizations
    - Data summary tables
    - Landscape and portrait orientation support
    - Professional styling and layout

    The generator uses ReportLab for PDF creation and PIL for image handling.
    It enforces a maximum file size of 5MB and aims for generation times under 10 seconds.
    """

    # Page size constants
    PAGE_SIZE_A4 = A4
    PAGE_SIZE_LETTER = letter

    # Margin constants (in inches)
    MARGIN_TOP = 0.75 * inch
    MARGIN_BOTTOM = 0.75 * inch
    MARGIN_LEFT = 0.75 * inch
    MARGIN_RIGHT = 0.75 * inch

    # Size limits
    MAX_SIZE_MB = 5.0
    MAX_SIZE_BYTES = int(MAX_SIZE_MB * 1024 * 1024)

    # Color scheme
    COLOR_HEADER = colors.HexColor("#1e3a8a")  # Dark blue
    COLOR_SUBHEADER = colors.HexColor("#3b82f6")  # Medium blue
    COLOR_TABLE_HEADER = colors.HexColor("#93c5fd")  # Light blue
    COLOR_TABLE_ROW_ALT = colors.HexColor("#f3f4f6")  # Light gray
    COLOR_TEXT = colors.HexColor("#1f2937")  # Dark gray
    COLOR_BORDER = colors.HexColor("#d1d5db")  # Medium gray

    def __init__(
        self,
        page_size: tuple[float, float] = PAGE_SIZE_A4,
        author: str = "GeoInfo Statistics Platform",
    ):
        """Initialize the PDF generator.

        Args:
            page_size: Default page size (default: A4)
            author: PDF metadata author field
        """
        self.page_size = page_size
        self.author = author
        self._styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self) -> None:
        """Set up custom paragraph styles for the PDF."""
        # Title style
        self._styles.add(
            ParagraphStyle(
                name="CustomTitle",
                parent=self._styles["Heading1"],
                fontSize=24,
                textColor=self.COLOR_HEADER,
                spaceAfter=12,
                alignment=TA_CENTER,
                fontName="Helvetica-Bold",
            )
        )

        # Section header style
        self._styles.add(
            ParagraphStyle(
                name="CustomHeading",
                parent=self._styles["Heading2"],
                fontSize=14,
                textColor=self.COLOR_SUBHEADER,
                spaceAfter=8,
                spaceBefore=12,
                fontName="Helvetica-Bold",
            )
        )

        # Metadata style
        self._styles.add(
            ParagraphStyle(
                name="Metadata",
                parent=self._styles["Normal"],
                fontSize=9,
                textColor=self.COLOR_TEXT,
                alignment=TA_LEFT,
            )
        )

        # Footer style
        self._styles.add(
            ParagraphStyle(
                name="Footer",
                parent=self._styles["Normal"],
                fontSize=8,
                textColor=colors.gray,
                alignment=TA_CENTER,
            )
        )

    def generate_report(
        self,
        metadata: PDFReportMetadata,
        orientation: Literal["landscape", "portrait"] = "landscape",
        visualizations: Optional[list[PDFVisualization]] = None,
        data_summary: Optional[PDFDataSummary] = None,
    ) -> bytes:
        """Generate a PDF report with the specified content.

        Args:
            metadata: Report metadata (title, dataset, filters, etc.)
            orientation: Page orientation ("landscape" or "portrait")
            visualizations: List of charts/maps to include
            data_summary: Data summary table to include

        Returns:
            PDF file as bytes

        Raises:
            PDFGenerationError: If PDF generation fails
            PDFSizeExceededError: If generated PDF exceeds size limit
        """
        try:
            # Create buffer for PDF
            buffer = io.BytesIO()

            # Set page size with orientation
            page_size = self._get_page_size(orientation)

            # Create PDF document
            doc = SimpleDocTemplate(
                buffer,
                pagesize=page_size,
                leftMargin=self.MARGIN_LEFT,
                rightMargin=self.MARGIN_RIGHT,
                topMargin=self.MARGIN_TOP,
                bottomMargin=self.MARGIN_BOTTOM,
                title=metadata.title,
                author=self.author,
            )

            # Build content
            story = []

            # Add header with metadata
            story.extend(self._build_header(metadata))

            # Add custom header if provided
            if metadata.custom_header:
                story.append(Paragraph(metadata.custom_header, self._styles["Metadata"]))
                story.append(Spacer(1, 0.2 * inch))

            # Add visualizations
            if visualizations:
                story.extend(self._build_visualizations(visualizations, page_size))

            # Add data summary table
            if data_summary:
                story.extend(self._build_data_summary(data_summary, page_size))

            # Build PDF
            doc.build(story, onFirstPage=self._add_footer, onLaterPages=self._add_footer)

            # Get PDF bytes
            pdf_bytes = buffer.getvalue()
            buffer.close()

            # Check size limit
            size_mb = len(pdf_bytes) / (1024 * 1024)
            if size_mb > self.MAX_SIZE_MB:
                raise PDFSizeExceededError(
                    message=f"Generated PDF size ({size_mb:.2f}MB) exceeds limit",
                    size_mb=size_mb,
                    limit_mb=self.MAX_SIZE_MB,
                )

            logger.info(
                "Generated PDF report: %s (%.2fMB, %d bytes)",
                metadata.title,
                size_mb,
                len(pdf_bytes),
            )

            return pdf_bytes

        except PDFSizeExceededError:
            raise
        except Exception as e:
            logger.exception("Failed to generate PDF report: %s", e)
            raise PDFGenerationError(
                message="Failed to generate PDF report",
                details=str(e),
            ) from e

    def _get_page_size(self, orientation: str) -> tuple[float, float]:
        """Get page size based on orientation.

        Args:
            orientation: "landscape" or "portrait"

        Returns:
            Page size tuple (width, height)
        """
        if orientation == "landscape":
            return landscape(self.page_size)
        return portrait(self.page_size)

    def _build_header(self, metadata: PDFReportMetadata) -> list:
        """Build the report header with metadata.

        Args:
            metadata: Report metadata

        Returns:
            List of Platypus flowables for the header
        """
        elements = []

        # Title
        elements.append(Paragraph(metadata.title, self._styles["CustomTitle"]))
        elements.append(Spacer(1, 0.2 * inch))

        # Dataset name
        elements.append(
            Paragraph(
                f"<b>Dataset:</b> {metadata.dataset_name}",
                self._styles["Metadata"],
            )
        )

        # Applied filters
        if metadata.filters:
            filters_text = self._format_filters(metadata.filters)
            elements.append(
                Paragraph(
                    f"<b>Applied Filters:</b> {filters_text}",
                    self._styles["Metadata"],
                )
            )

        # Generation timestamp
        timestamp_str = metadata.generated_at.strftime("%Y-%m-%d %H:%M:%S UTC")
        elements.append(
            Paragraph(
                f"<b>Generated:</b> {timestamp_str}",
                self._styles["Metadata"],
            )
        )

        # Generated by
        if metadata.generated_by:
            elements.append(
                Paragraph(
                    f"<b>Generated by:</b> {metadata.generated_by}",
                    self._styles["Metadata"],
                )
            )

        elements.append(Spacer(1, 0.3 * inch))

        return elements

    def _format_filters(self, filters: dict[str, Any]) -> str:
        """Format filters dictionary as readable text.

        Args:
            filters: Dictionary of filter key-value pairs

        Returns:
            Formatted filter string
        """
        if not filters:
            return "None"

        filter_parts = []
        for key, value in filters.items():
            # Format key (capitalize and replace underscores)
            formatted_key = key.replace("_", " ").title()

            # Format value (handle lists and nested structures)
            if isinstance(value, (list, tuple)):
                formatted_value = ", ".join(str(v) for v in value)
            elif isinstance(value, dict):
                formatted_value = "; ".join(f"{k}={v}" for k, v in value.items())
            else:
                formatted_value = str(value)

            filter_parts.append(f"{formatted_key}: {formatted_value}")

        return " | ".join(filter_parts)

    def _build_visualizations(
        self,
        visualizations: list[PDFVisualization],
        page_size: tuple[float, float],
    ) -> list:
        """Build visualization elements (charts/maps).

        Args:
            visualizations: List of visualizations to include
            page_size: Page size for sizing calculations

        Returns:
            List of Platypus flowables for visualizations
        """
        elements = []

        for viz in visualizations:
            try:
                # Add section header if caption provided
                if viz.caption:
                    elements.append(Paragraph(viz.caption, self._styles["CustomHeading"]))
                    elements.append(Spacer(1, 0.1 * inch))

                # Load image
                image = Image.open(io.BytesIO(viz.image_bytes))

                # Calculate dimensions
                width, height = self._calculate_image_size(
                    image,
                    viz.width_inches,
                    viz.height_inches,
                    page_size,
                )

                # Add image to PDF
                from reportlab.platypus import Image as RLImage

                rl_image = RLImage(io.BytesIO(viz.image_bytes), width=width, height=height)
                elements.append(rl_image)
                elements.append(Spacer(1, 0.2 * inch))

            except Exception as e:
                logger.warning("Failed to add visualization: %s", e)
                elements.append(
                    Paragraph(
                        f"<i>Visualization could not be rendered: {e}</i>",
                        self._styles["Normal"],
                    )
                )
                elements.append(Spacer(1, 0.2 * inch))

        return elements

    def _calculate_image_size(
        self,
        image: Image.Image,
        width_inches: Optional[float],
        height_inches: Optional[float],
        page_size: tuple[float, float],
    ) -> tuple[float, float]:
        """Calculate image size for PDF, preserving aspect ratio.

        Args:
            image: PIL Image object
            width_inches: Desired width in inches (None for auto)
            height_inches: Desired height in inches (None for auto)
            page_size: Page size for maximum bounds

        Returns:
            Tuple of (width, height) in points
        """
        # Get image dimensions
        img_width, img_height = image.size
        aspect_ratio = img_width / img_height

        # Calculate available space (page width minus margins)
        max_width = page_size[0] - self.MARGIN_LEFT - self.MARGIN_RIGHT
        max_height = page_size[1] - self.MARGIN_TOP - self.MARGIN_BOTTOM - (2 * inch)

        # Use specified dimensions or calculate from aspect ratio
        if width_inches and height_inches:
            width = width_inches * inch
            height = height_inches * inch
        elif width_inches:
            width = width_inches * inch
            height = width / aspect_ratio
        elif height_inches:
            height = height_inches * inch
            width = height * aspect_ratio
        else:
            # Auto-size to fit available space
            width = min(max_width, 6 * inch)  # Default to 6 inches wide
            height = width / aspect_ratio

        # Ensure image fits on page
        if width > max_width:
            width = max_width
            height = width / aspect_ratio

        if height > max_height:
            height = max_height
            width = height * aspect_ratio

        return width, height

    def _build_data_summary(
        self,
        data_summary: PDFDataSummary,
        page_size: tuple[float, float],
    ) -> list:
        """Build data summary table.

        Args:
            data_summary: Data summary configuration
            page_size: Page size for table sizing

        Returns:
            List of Platypus flowables for the data table
        """
        elements = []

        # Add table title
        if data_summary.title:
            elements.append(Paragraph(data_summary.title, self._styles["CustomHeading"]))
            elements.append(Spacer(1, 0.1 * inch))

        # Build table data
        table_data = [data_summary.headers] + data_summary.rows

        # Calculate available width
        available_width = page_size[0] - self.MARGIN_LEFT - self.MARGIN_RIGHT

        # Create table
        table = Table(table_data, repeatRows=1)

        # Apply table style
        table.setStyle(
            TableStyle(
                [
                    # Header styling
                    ("BACKGROUND", (0, 0), (-1, 0), self.COLOR_TABLE_HEADER),
                    ("TEXTCOLOR", (0, 0), (-1, 0), self.COLOR_HEADER),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                    ("TOPPADDING", (0, 0), (-1, 0), 8),
                    # Data rows styling
                    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 1), (-1, -1), 9),
                    ("TEXTCOLOR", (0, 1), (-1, -1), self.COLOR_TEXT),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, self.COLOR_TABLE_ROW_ALT]),
                    ("TOPPADDING", (0, 1), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
                    # Borders
                    ("GRID", (0, 0), (-1, -1), 0.5, self.COLOR_BORDER),
                    ("LINEBELOW", (0, 0), (-1, 0), 1, self.COLOR_HEADER),
                    # Alignment
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )

        elements.append(table)
        elements.append(Spacer(1, 0.2 * inch))

        return elements

    def _add_footer(self, canvas_obj: canvas.Canvas, doc: SimpleDocTemplate) -> None:
        """Add footer to each page.

        Args:
            canvas_obj: ReportLab Canvas object
            doc: Document template
        """
        canvas_obj.saveState()

        # Footer text
        footer_text = f"Generated by {self.author} | Page {doc.page}"

        # Draw footer
        canvas_obj.setFont("Helvetica", 8)
        canvas_obj.setFillColor(colors.gray)
        canvas_obj.drawCentredString(
            doc.pagesize[0] / 2,
            self.MARGIN_BOTTOM / 2,
            footer_text,
        )

        canvas_obj.restoreState()
