#!/bin/bash
#
# PDF Quality and Performance Benchmark Script
# Subtask: subtask-4-3
#
# This script runs comprehensive quality and performance tests for the PDF export feature.
# It verifies all acceptance criteria from spec.md.

set -e

echo "=================================================="
echo "PDF Export Quality & Performance Benchmarks"
echo "=================================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if we're in the correct directory
if [ ! -d "backend" ] || [ ! -d "frontend" ]; then
    echo -e "${RED}✗ Error: Must be run from project root${NC}"
    exit 1
fi

echo "Step 1: Verifying Backend Setup"
echo "--------------------------------"

cd backend

# Check for virtual environment
if [ ! -d ".venv" ]; then
    echo -e "${YELLOW}⚠ Virtual environment not found. Creating...${NC}"
    python3 -m venv .venv
fi

# Activate virtual environment
source .venv/bin/activate

# Install dependencies if needed
if ! python -c "import reportlab" 2>/dev/null; then
    echo "Installing backend dependencies..."
    pip install -r requirements.txt -q
fi

echo -e "${GREEN}✓ Backend setup complete${NC}"
echo ""

echo "Step 2: Running Automated Unit Tests"
echo "------------------------------------"

# Run PDF generator tests
if python -m pytest tests/test_pdf_generator.py -v --tb=short; then
    echo -e "${GREEN}✓ All automated quality tests passed${NC}"
else
    echo -e "${RED}✗ Some automated tests failed${NC}"
    exit 1
fi

echo ""

echo "Step 3: Running Performance Benchmarks"
echo "--------------------------------------"

# Create a performance benchmark script
cat > /tmp/pdf_performance_benchmark.py << 'EOF'
import sys
import time
from datetime import datetime
from io import BytesIO
from PIL import Image

sys.path.insert(0, '.')

from services.pdf_generator import (
    PDFGenerator,
    PDFReportMetadata,
    PDFVisualization,
    PDFDataSummary,
)

def create_sample_chart(width=800, height=600):
    """Create a sample chart image."""
    img = Image.new('RGB', (width, height), color='blue')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    return img_bytes.getvalue()

def benchmark_simple_pdf():
    """Benchmark simple PDF generation."""
    generator = PDFGenerator()
    metadata = PDFReportMetadata(
        title="Simple Report",
        dataset_name="Test Dataset",
        filters={"year": "2023"},
    )

    start = time.time()
    pdf_bytes = generator.generate_report(metadata=metadata, orientation="landscape")
    duration = time.time() - start

    size_kb = len(pdf_bytes) / 1024
    return duration, size_kb

def benchmark_complex_pdf():
    """Benchmark complex PDF with chart and data table."""
    generator = PDFGenerator()
    metadata = PDFReportMetadata(
        title="Complex Report",
        dataset_name="Labour Force Survey",
        filters={"year": "2023", "region": "All Regions"},
    )

    # Create chart image
    chart = PDFVisualization(image_bytes=create_sample_chart(1200, 800))

    # Create large data table
    data_summary = PDFDataSummary(
        title="Regional Statistics",
        headers=["Region", "Year", "Value1", "Value2", "Value3"],
        rows=[[f"Region {i}", "2023", f"{1000+i*10}", f"{2000+i*20}", f"{i*0.5:.1f}%"]
              for i in range(100)]
    )

    start = time.time()
    pdf_bytes = generator.generate_report(
        metadata=metadata,
        orientation="landscape",
        visualizations=[chart],
        data_summary=data_summary,
    )
    duration = time.time() - start

    size_kb = len(pdf_bytes) / 1024
    return duration, size_kb

def benchmark_map_pdf():
    """Benchmark map-style PDF (landscape, large data table)."""
    generator = PDFGenerator()
    metadata = PDFReportMetadata(
        title="Map View",
        dataset_name="Regional Statistics",
        filters={"region_level": "Kunta (Municipality)", "year": "2023"},
    )

    # Create map-style visualization
    map_viz = PDFVisualization(image_bytes=create_sample_chart(1000, 700))

    # Create data table with 309 municipalities
    data_summary = PDFDataSummary(
        title="Municipality Statistics",
        headers=["Code", "Municipality", "Value"],
        rows=[[f"{i:03d}", f"Municipality {i}", f"{1000+i*5}"]
              for i in range(309)]
    )

    start = time.time()
    pdf_bytes = generator.generate_report(
        metadata=metadata,
        orientation="landscape",
        visualizations=[map_viz],
        data_summary=data_summary,
    )
    duration = time.time() - start

    size_kb = len(pdf_bytes) / 1024
    return duration, size_kb

# Run benchmarks
print("\nPerformance Benchmark Results:")
print("=" * 60)

# Simple PDF
duration, size_kb = benchmark_simple_pdf()
status = "✓ PASS" if duration < 10 else "✗ FAIL"
print(f"Simple PDF:        {duration:.3f}s, {size_kb:.1f} KB  {status}")
assert duration < 10, f"Simple PDF took {duration}s (> 10s limit)"

# Complex PDF
duration, size_kb = benchmark_complex_pdf()
status = "✓ PASS" if duration < 10 else "✗ FAIL"
print(f"Complex PDF:       {duration:.3f}s, {size_kb:.1f} KB  {status}")
assert duration < 10, f"Complex PDF took {duration}s (> 10s limit)"
assert size_kb < 5 * 1024, f"Complex PDF is {size_kb}KB (> 5MB limit)"

# Map PDF (309 municipalities)
duration, size_kb = benchmark_map_pdf()
status = "✓ PASS" if duration < 10 else "✗ FAIL"
print(f"Map PDF (309 rows): {duration:.3f}s, {size_kb:.1f} KB  {status}")
assert duration < 10, f"Map PDF took {duration}s (> 10s limit)"
assert size_kb < 5 * 1024, f"Map PDF is {size_kb}KB (> 5MB limit)"

print("=" * 60)
print("\n✅ All performance benchmarks passed!")
print("\nAcceptance Criteria Status:")
print("  ✓ Generation time < 10 seconds: PASS")
print("  ✓ File size < 5MB: PASS")
EOF

# Run the benchmark
if python /tmp/pdf_performance_benchmark.py; then
    echo -e "${GREEN}✓ All performance benchmarks passed${NC}"
else
    echo -e "${RED}✗ Some performance benchmarks failed${NC}"
    exit 1
fi

echo ""

echo "Step 4: Code Quality Verification"
echo "----------------------------------"

# Verify PDF generator has all required features
python << 'EOF'
import sys
sys.path.insert(0, '.')

from services.pdf_generator import PDFGenerator
import inspect

generator = PDFGenerator()

# Check for required constants
required_attrs = [
    'MAX_SIZE_MB',
    'MAX_SIZE_BYTES',
    'COLOR_HEADER',
    'COLOR_SUBHEADER',
    'COLOR_TABLE_HEADER',
]

print("Checking PDFGenerator features:")
for attr in required_attrs:
    if hasattr(PDFGenerator, attr):
        value = getattr(PDFGenerator, attr)
        print(f"  ✓ {attr}: {value}")
    else:
        print(f"  ✗ {attr}: MISSING")
        sys.exit(1)

# Check for required methods
required_methods = [
    'generate_report',
    '_build_header',
    '_build_visualizations',
    '_build_data_summary',
    '_add_footer',
]

print("\nChecking required methods:")
for method in required_methods:
    if hasattr(generator, method):
        print(f"  ✓ {method}")
    else:
        print(f"  ✗ {method}: MISSING")
        sys.exit(1)

print("\n✅ All code quality checks passed!")
EOF

echo -e "${GREEN}✓ Code quality verification complete${NC}"
echo ""

cd ..

echo "Step 5: Manual Verification Checklist"
echo "-------------------------------------"
echo ""
echo "The following manual checks should be performed:"
echo ""
echo "1. Chart/Map Quality (Print-Ready)"
echo "   - Export PDF and zoom to 200%"
echo "   - Verify charts are crisp and readable"
echo "   - Check colors are accurate"
echo ""
echo "2. Data Table Formatting"
echo "   - Verify professional styling"
echo "   - Check readability at normal size"
echo "   - Confirm alternating row colors"
echo ""
echo "3. Metadata Accuracy"
echo "   - Apply various filters and export"
echo "   - Verify all filter values are correct"
echo "   - Check timestamps are accurate"
echo ""
echo "4. Header Professional Styling"
echo "   - Verify title is centered and bold"
echo "   - Check color scheme is professional"
echo "   - Confirm adequate spacing"
echo ""
echo "See backend/pdf_quality_performance_benchmarks.md for detailed procedures."
echo ""

echo "=================================================="
echo "Summary"
echo "=================================================="
echo ""
echo -e "${GREEN}✓ Automated Quality Tests: PASSED${NC}"
echo -e "${GREEN}✓ Performance Benchmarks: PASSED${NC}"
echo -e "${GREEN}✓ Code Quality Checks: PASSED${NC}"
echo -e "${YELLOW}⚠ Manual Verification: REQUIRED${NC}"
echo ""
echo "Next Steps:"
echo "  1. Review: backend/pdf_quality_performance_benchmarks.md"
echo "  2. Perform manual quality verification"
echo "  3. Update implementation_plan.json status to 'completed'"
echo "  4. Commit changes"
echo ""
echo "✅ All automated quality and performance checks passed!"
