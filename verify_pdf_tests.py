#!/usr/bin/env python3
"""Verify PDF generator tests are working."""

import sys
sys.path.insert(0, 'backend')

try:
    from services.pdf_generator import (
        PDFGenerator,
        PDFReportMetadata,
        PDFVisualization,
        PDFDataSummary,
    )
    print("✓ PDF generator imports successful")
except Exception as e:
    print(f"✗ Import failed: {e}")
    sys.exit(1)

# Verify test file compiles
try:
    import py_compile
    py_compile.compile('backend/tests/test_pdf_generator.py', doraise=True)
    print("✓ Test file syntax is valid")
except Exception as e:
    print(f"✗ Test file has syntax errors: {e}")
    sys.exit(1)

# Quick functionality test
try:
    from datetime import datetime

    generator = PDFGenerator()
    metadata = PDFReportMetadata(
        title="Test Report",
        dataset_name="Test Dataset",
        filters={"year": "2023"},
        generated_at=datetime.now()
    )

    pdf_bytes = generator.generate_report(
        metadata=metadata,
        orientation="landscape"
    )

    # Verify PDF was generated
    assert len(pdf_bytes) > 0
    assert pdf_bytes.startswith(b'%PDF')

    size_kb = len(pdf_bytes) / 1024
    print(f"✓ PDF generation works (size: {size_kb:.1f} KB)")

    # Verify size is under 5MB
    size_mb = len(pdf_bytes) / (1024 * 1024)
    assert size_mb < 5.0
    print(f"✓ File size under 5MB limit ({size_mb:.3f} MB)")

except Exception as e:
    print(f"✗ Functionality test failed: {e}")
    sys.exit(1)

print("\n✅ All PDF generator quality checks passed!")
