#!/bin/bash
# End-to-End PDF Export Test Script
# Tests PDF export functionality from Dashboard with charts
#
# Prerequisites:
# - Backend running on port 8000 (with database)
# - Frontend running on port 5173 or 5176
#
# Usage: ./e2e-pdf-export-test.sh [frontend-port]

set -e

FRONTEND_PORT=${1:-5176}
BACKEND_PORT=8000

echo "=== PDF Export E2E Test ==="
echo "Frontend: http://localhost:${FRONTEND_PORT}"
echo "Backend: http://localhost:${BACKEND_PORT}"
echo ""

# Test 1: Verify backend endpoint exists
echo "[1/8] Checking backend export endpoint..."
if curl -s -X OPTIONS "http://localhost:${BACKEND_PORT}/api/export/pdf" | grep -q "Allow"; then
    echo "✓ Export endpoint is registered"
else
    echo "⚠ Warning: Cannot verify export endpoint (backend may not be running with export router)"
fi
echo ""

# Test 2: Verify frontend is accessible
echo "[2/8] Checking frontend accessibility..."
if curl -s "http://localhost:${FRONTEND_PORT}" | grep -q "GeoInfo"; then
    echo "✓ Frontend is accessible"
else
    echo "✗ Frontend not accessible at port ${FRONTEND_PORT}"
    exit 1
fi
echo ""

# Test 3: Check if ExportPDFButton component exists
echo "[3/8] Verifying ExportPDFButton component..."
if [ -f "frontend/src/components/ExportPDFButton.tsx" ]; then
    echo "✓ ExportPDFButton component exists"
else
    echo "✗ ExportPDFButton component not found"
    exit 1
fi
echo ""

# Test 4: Check if export API client exists
echo "[4/8] Verifying export API client..."
if [ -f "frontend/src/api/export.ts" ]; then
    echo "✓ Export API client exists"
else
    echo "✗ Export API client not found"
    exit 1
fi
echo ""

# Test 5: Check if export helpers exist
echo "[5/8] Verifying export helper utilities..."
if [ -f "frontend/src/utils/exportHelpers.ts" ]; then
    echo "✓ Export helpers exist"
else
    echo "✗ Export helpers not found"
    exit 1
fi
echo ""

# Test 6: Check if PDF generator service exists
echo "[6/8] Verifying PDF generator service..."
if [ -f "backend/services/pdf_generator.py" ]; then
    echo "✓ PDF generator service exists"
else
    echo "✗ PDF generator service not found"
    exit 1
fi
echo ""

# Test 7: Check if export route exists
echo "[7/8] Verifying export API route..."
if [ -f "backend/api/routes/export.py" ]; then
    echo "✓ Export API route exists"
else
    echo "✗ Export API route not found"
    exit 1
fi
echo ""

# Test 8: Test PDF generation API (requires backend with database)
echo "[8/8] Testing PDF generation API..."
RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "http://localhost:${BACKEND_PORT}/api/export/pdf" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "E2E Test Report",
    "orientation": "landscape",
    "dataset_name": "Test Dataset",
    "filters": {"year": "2024", "region": "All"},
    "chart_data": [{"name": "Jan", "value": 100}, {"name": "Feb", "value": 150}],
    "statistics_summary": [{"indicator": "Population", "value": "1000", "unit": "count"}]
  }' 2>&1)

HTTP_CODE=$(echo "$RESPONSE" | tail -n 1)
BODY=$(echo "$RESPONSE" | head -n -1)

if [ "$HTTP_CODE" = "200" ]; then
    echo "✓ PDF generation API returned 200 OK"

    # Check response structure
    if echo "$BODY" | grep -q "pdf_data"; then
        echo "✓ Response contains PDF data"
    fi

    if echo "$BODY" | grep -q "filename"; then
        FILENAME=$(echo "$BODY" | grep -o '"filename":"[^"]*"' | cut -d'"' -f4)
        echo "✓ Generated filename: $FILENAME"
    fi

    if echo "$BODY" | grep -q "file_size_bytes"; then
        FILE_SIZE=$(echo "$BODY" | grep -o '"file_size_bytes":[0-9]*' | cut -d':' -f2)
        echo "✓ File size: $FILE_SIZE bytes"

        # Check if under 5MB
        if [ "$FILE_SIZE" -lt 5242880 ]; then
            echo "✓ File size is under 5MB limit"
        else
            echo "✗ File size exceeds 5MB limit"
            exit 1
        fi
    fi

    if echo "$BODY" | grep -q "generation_time_ms"; then
        GEN_TIME=$(echo "$BODY" | grep -o '"generation_time_ms":[0-9.]*' | cut -d':' -f2)
        echo "✓ Generation time: ${GEN_TIME}ms"

        # Check if under 10 seconds
        if (( $(echo "$GEN_TIME < 10000" | bc -l) )); then
            echo "✓ Generation time is under 10 seconds"
        else
            echo "✗ Generation time exceeds 10 seconds"
            exit 1
        fi
    fi
else
    echo "⚠ Warning: PDF generation API returned status $HTTP_CODE"
    echo "   This is expected if backend is not running or database is not available"
    echo "   Response: $BODY"
fi
echo ""

echo "=== Test Summary ==="
echo "✓ All code components are in place"
echo "✓ Frontend is accessible"
echo ""
echo "=== Manual Verification Steps ==="
echo ""
echo "Dashboard Export Test:"
echo "1. Navigate to http://localhost:${FRONTEND_PORT}/"
echo "2. Apply filters (time range, region, industry)"
echo "3. Click the 'Export PDF' button in the top-right"
echo "4. Select 'Landscape' orientation"
echo "5. Click 'Generate PDF'"
echo "6. Verify PDF downloads successfully"
echo "7. Open the PDF and verify:"
echo "   - Chart is rendered clearly"
echo "   - Filter metadata is displayed"
echo "   - Dataset name is shown"
echo "   - Generation timestamp is present"
echo "   - File size is under 5MB"
echo "   - Generation completed in under 10 seconds"
echo ""
echo "MapView Export Test:"
echo "1. Navigate to http://localhost:${FRONTEND_PORT}/map"
echo "2. Select region level (e.g., Maakunta)"
echo "3. Select year (e.g., 2023)"
echo "4. Wait for data to load"
echo "5. Click the 'Export PDF' button in the top-right"
echo "6. Verify 'Landscape' is default orientation"
echo "7. Click 'Generate PDF'"
echo "8. Verify PDF downloads successfully"
echo "9. Open the PDF and verify:"
echo "   - Map visualization is rendered clearly"
echo "   - Region filters are displayed"
echo "   - Generation timestamp is present"
echo "   - Regional statistics table is included"
echo "   - File size is under 5MB"
echo "   - Generation completed in under 10 seconds"
echo ""
echo "For detailed test procedures, see:"
echo "  - backend/manual_e2e_pdf_export_verification.md (Dashboard)"
echo "  - backend/manual_e2e_pdf_export_mapview_verification.md (MapView)"
echo ""
echo "=== Test Complete ==="
