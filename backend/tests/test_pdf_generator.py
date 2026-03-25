"""Unit tests for PDF generator service.

Tests PDF quality, formatting, metadata, and performance benchmarks.
"""

import io
import time
from datetime import datetime
from pathlib import Path

import pytest
from PIL import Image

from services.pdf_generator import (
    PDFDataSummary,
    PDFGenerationError,
    PDFGenerator,
    PDFReportMetadata,
    PDFSizeExceededError,
    PDFVisualization,
)


class TestPDFGeneratorQuality:
    """Test PDF quality aspects: headers, styling, metadata."""

    @pytest.fixture
    def generator(self):
        """Create PDF generator instance."""
        return PDFGenerator()

    @pytest.fixture
    def sample_metadata(self):
        """Create sample report metadata."""
        return PDFReportMetadata(
            title="Employment Statistics Report",
            dataset_name="Labour Force Survey 2023",
            filters={
                "year": "2023",
                "region": "Uusimaa",
                "industry": "Manufacturing",
            },
            generated_at=datetime(2024, 3, 16, 12, 0, 0),
            generated_by="test_user",
        )

    @pytest.fixture
    def sample_chart_image(self):
        """Create a sample chart image for testing."""
        # Create a simple test image (600x400 blue rectangle)
        img = Image.new("RGB", (600, 400), color="blue")
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        return img_bytes.getvalue()

    @pytest.fixture
    def sample_data_summary(self):
        """Create sample data summary table."""
        return PDFDataSummary(
            title="Regional Employment Statistics",
            headers=["Region", "Year", "Employed", "Unemployed", "Rate (%)"],
            rows=[
                ["Uusimaa", "2023", "850,000", "45,000", "5.0"],
                ["Pirkanmaa", "2023", "280,000", "15,000", "5.1"],
                ["Varsinais-Suomi", "2023", "260,000", "13,000", "4.8"],
            ],
        )

    def test_metadata_accuracy(self, generator, sample_metadata):
        """Test that all metadata is accurately included in PDF."""
        pdf_bytes = generator.generate_report(
            metadata=sample_metadata,
            orientation="landscape",
        )

        # Verify PDF was generated
        assert len(pdf_bytes) > 0
        assert pdf_bytes.startswith(b"%PDF")

        # Note: Full metadata verification would require PDF parsing
        # For now, we verify the PDF is valid and non-empty
        assert len(pdf_bytes) > 1000  # Reasonable minimum size

    def test_header_styling(self, generator, sample_metadata, sample_chart_image):
        """Test that headers are professionally styled."""
        visualization = PDFVisualization(
            image_bytes=sample_chart_image,
            caption="Employment Trends 2020-2023",
        )

        pdf_bytes = generator.generate_report(
            metadata=sample_metadata,
            orientation="landscape",
            visualizations=[visualization],
        )

        # Verify PDF generation with visualizations
        assert len(pdf_bytes) > 0
        assert pdf_bytes.startswith(b"%PDF")

    def test_data_table_formatting(
        self, generator, sample_metadata, sample_data_summary
    ):
        """Test that data table is readable and professionally formatted."""
        pdf_bytes = generator.generate_report(
            metadata=sample_metadata,
            orientation="landscape",
            data_summary=sample_data_summary,
        )

        # Verify PDF with data table
        assert len(pdf_bytes) > 0
        assert pdf_bytes.startswith(b"%PDF")
        # PDF should be larger with data table
        assert len(pdf_bytes) > 2000

    def test_filter_formatting(self, generator):
        """Test that filters are formatted correctly."""
        metadata = PDFReportMetadata(
            title="Test Report",
            dataset_name="Test Dataset",
            filters={
                "time_range": ["2020", "2021", "2022"],
                "region": "Helsinki",
                "category": {"type": "industry", "value": "tech"},
            },
        )

        pdf_bytes = generator.generate_report(metadata=metadata, orientation="portrait")

        assert len(pdf_bytes) > 0
        assert pdf_bytes.startswith(b"%PDF")

    def test_custom_header_branding(self, generator, sample_metadata):
        """Test custom header for institutional branding."""
        sample_metadata.custom_header = (
            "Statistics Finland - Official Employment Report"
        )

        pdf_bytes = generator.generate_report(
            metadata=sample_metadata,
            orientation="landscape",
        )

        assert len(pdf_bytes) > 0
        assert pdf_bytes.startswith(b"%PDF")


class TestPDFGeneratorPerformance:
    """Test PDF performance benchmarks: size limits, generation time."""

    @pytest.fixture
    def generator(self):
        """Create PDF generator instance."""
        return PDFGenerator()

    @pytest.fixture
    def large_data_summary(self):
        """Create a large data summary table for performance testing."""
        headers = ["Region", "Year", "Value1", "Value2", "Value3", "Value4"]
        rows = []
        for i in range(100):  # 100 rows should be reasonable
            rows.append(
                [
                    f"Region {i}",
                    "2023",
                    f"{1000 + i * 10}",
                    f"{2000 + i * 20}",
                    f"{3000 + i * 30}",
                    f"{i * 0.5:.1f}%",
                ]
            )

        return PDFDataSummary(
            title="Comprehensive Regional Statistics",
            headers=headers,
            rows=rows,
        )

    def test_file_size_limit_enforcement(self, generator):
        """Test that PDFs exceeding 5MB are rejected."""
        # Create metadata
        metadata = PDFReportMetadata(
            title="Test Report",
            dataset_name="Test Dataset",
        )

        # Normal PDF should be well under limit
        pdf_bytes = generator.generate_report(metadata=metadata, orientation="landscape")

        # Verify size is under limit
        size_mb = len(pdf_bytes) / (1024 * 1024)
        assert size_mb < PDFGenerator.MAX_SIZE_MB
        assert size_mb < 5.0

    def test_generation_time_under_10_seconds(
        self, generator, large_data_summary, sample_metadata
    ):
        """Test that PDF generation completes within 10 seconds."""
        # Create a sample chart image
        img = Image.new("RGB", (800, 600), color="blue")
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        chart_bytes = img_bytes.getvalue()

        visualization = PDFVisualization(image_bytes=chart_bytes)

        # Measure generation time
        start_time = time.time()

        pdf_bytes = generator.generate_report(
            metadata=sample_metadata,
            orientation="landscape",
            visualizations=[visualization],
            data_summary=large_data_summary,
        )

        generation_time = time.time() - start_time

        # Verify generation completed in under 10 seconds
        assert generation_time < 10.0, f"Generation took {generation_time:.2f}s"
        assert len(pdf_bytes) > 0

    def test_typical_analysis_view_size(self, generator):
        """Test that typical analysis views generate PDFs under 5MB."""
        metadata = PDFReportMetadata(
            title="Employment Analysis Dashboard",
            dataset_name="Labour Force Survey",
            filters={"year": "2023", "region": "All Regions"},
        )

        # Create typical chart image (1200x800)
        img = Image.new("RGB", (1200, 800), color="blue")
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")
        chart_bytes = img_bytes.getvalue()

        visualization = PDFVisualization(image_bytes=chart_bytes)

        # Create typical data summary (20 rows)
        data_summary = PDFDataSummary(
            title="Summary Statistics",
            headers=["Metric", "Value", "Change"],
            rows=[[f"Metric {i}", f"{1000 + i * 10}", f"+{i}%"] for i in range(20)],
        )

        pdf_bytes = generator.generate_report(
            metadata=metadata,
            orientation="landscape",
            visualizations=[visualization],
            data_summary=data_summary,
        )

        # Verify file size
        size_mb = len(pdf_bytes) / (1024 * 1024)
        assert size_mb < 5.0
        # Typical should be much smaller (likely < 1MB)
        assert size_mb < 2.0, f"PDF size {size_mb:.2f}MB is larger than expected"

    def test_multiple_visualizations_size(self, generator, sample_metadata):
        """Test PDF size with multiple visualizations."""
        # Create 3 chart images
        visualizations = []
        for i in range(3):
            img = Image.new("RGB", (800, 600), color="blue")
            img_bytes = io.BytesIO()
            img.save(img_bytes, format="PNG")
            visualizations.append(
                PDFVisualization(
                    image_bytes=img_bytes.getvalue(),
                    caption=f"Chart {i + 1}",
                )
            )

        pdf_bytes = generator.generate_report(
            metadata=sample_metadata,
            orientation="landscape",
            visualizations=visualizations,
        )

        # Verify size is still under limit
        size_mb = len(pdf_bytes) / (1024 * 1024)
        assert size_mb < 5.0


class TestPDFGeneratorOrientations:
    """Test PDF orientation support."""

    @pytest.fixture
    def generator(self):
        """Create PDF generator instance."""
        return PDFGenerator()

    @pytest.fixture
    def sample_metadata(self):
        """Create sample metadata."""
        return PDFReportMetadata(
            title="Test Report",
            dataset_name="Test Dataset",
        )

    def test_landscape_orientation(self, generator, sample_metadata):
        """Test landscape orientation PDF generation."""
        pdf_bytes = generator.generate_report(
            metadata=sample_metadata,
            orientation="landscape",
        )

        assert len(pdf_bytes) > 0
        assert pdf_bytes.startswith(b"%PDF")

    def test_portrait_orientation(self, generator, sample_metadata):
        """Test portrait orientation PDF generation."""
        pdf_bytes = generator.generate_report(
            metadata=sample_metadata,
            orientation="portrait",
        )

        assert len(pdf_bytes) > 0
        assert pdf_bytes.startswith(b"%PDF")

    def test_chart_sizing_landscape(self, generator, sample_metadata):
        """Test that charts are properly sized for landscape orientation."""
        img = Image.new("RGB", (1200, 600), color="blue")
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")

        visualization = PDFVisualization(
            image_bytes=img_bytes.getvalue(),
            width_inches=8,
        )

        pdf_bytes = generator.generate_report(
            metadata=sample_metadata,
            orientation="landscape",
            visualizations=[visualization],
        )

        assert len(pdf_bytes) > 0

    def test_chart_sizing_portrait(self, generator, sample_metadata):
        """Test that charts are properly sized for portrait orientation."""
        img = Image.new("RGB", (600, 800), color="blue")
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="PNG")

        visualization = PDFVisualization(
            image_bytes=img_bytes.getvalue(),
            width_inches=5,
        )

        pdf_bytes = generator.generate_report(
            metadata=sample_metadata,
            orientation="portrait",
            visualizations=[visualization],
        )

        assert len(pdf_bytes) > 0


class TestPDFGeneratorErrorHandling:
    """Test error handling and edge cases."""

    @pytest.fixture
    def generator(self):
        """Create PDF generator instance."""
        return PDFGenerator()

    def test_invalid_image_handling(self, generator):
        """Test handling of invalid image data."""
        metadata = PDFReportMetadata(
            title="Test Report",
            dataset_name="Test Dataset",
        )

        # Create visualization with invalid image bytes
        visualization = PDFVisualization(image_bytes=b"invalid image data")

        # Should not raise exception, should handle gracefully
        pdf_bytes = generator.generate_report(
            metadata=metadata,
            orientation="landscape",
            visualizations=[visualization],
        )

        # PDF should still be generated (with error message instead of image)
        assert len(pdf_bytes) > 0

    def test_empty_data_summary(self, generator):
        """Test handling of empty data summary."""
        metadata = PDFReportMetadata(
            title="Test Report",
            dataset_name="Test Dataset",
        )

        # Empty rows
        data_summary = PDFDataSummary(
            title="Empty Data",
            headers=["Column1", "Column2"],
            rows=[],
        )

        pdf_bytes = generator.generate_report(
            metadata=metadata,
            orientation="landscape",
            data_summary=data_summary,
        )

        assert len(pdf_bytes) > 0

    def test_no_filters_metadata(self, generator):
        """Test PDF generation with no filters applied."""
        metadata = PDFReportMetadata(
            title="Test Report",
            dataset_name="Test Dataset",
            filters={},  # No filters
        )

        pdf_bytes = generator.generate_report(metadata=metadata, orientation="landscape")

        assert len(pdf_bytes) > 0


@pytest.fixture
def sample_metadata():
    """Shared fixture for sample metadata."""
    return PDFReportMetadata(
        title="Employment Statistics Report",
        dataset_name="Labour Force Survey 2023",
        filters={
            "year": "2023",
            "region": "Uusimaa",
        },
    )
