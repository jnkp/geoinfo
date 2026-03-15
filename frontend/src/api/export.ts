/**
 * TanStack Query hooks and utilities for PDF export operations.
 *
 * This module provides functions for:
 * - Generating PDF reports from analysis views
 * - Downloading generated PDFs to the user's device
 *
 * Uses TanStack Query v5 for managing export state and error handling.
 *
 * @example
 * // Export PDF with mutation hook
 * const { mutate: exportPDF, isPending } = useExportPDF();
 * exportPDF({
 *   title: 'Regional Population Analysis',
 *   orientation: 'landscape',
 *   filters: { year: 2023, region_level: 'maakunta' },
 *   chart_image: chartBase64,
 *   statistics_summary: tableData,
 * });
 *
 * @example
 * // Direct export function
 * await exportPDFReport({
 *   title: 'Analysis Report',
 *   orientation: 'portrait',
 *   filters: {},
 *   statistics_summary: [],
 * }, true); // true = auto-download
 */

import {
  useMutation,
  type UseMutationOptions,
} from '@tanstack/react-query';

import { apiClient } from './client';
import type {
  PDFExportRequest,
  PDFExportResponse,
} from '../types/api';

// =============================================================================
// Export Functions
// =============================================================================

/**
 * Export a PDF report from the current analysis view.
 *
 * This function sends the export request to the backend, receives the
 * generated PDF as base64-encoded data, and optionally triggers a download.
 *
 * @param request - PDF export request with visualization data and metadata
 * @param autoDownload - If true, automatically trigger browser download
 * @returns PDF export response with file data and metadata
 * @throws ApiError if export fails
 *
 * @example
 * const response = await exportPDFReport({
 *   title: 'Population Analysis 2023',
 *   orientation: 'landscape',
 *   dataset_name: 'Väkiluku',
 *   filters: { year: 2023, region_level: 'maakunta' },
 *   chart_image: base64ChartImage,
 *   statistics_summary: [
 *     { region: 'Uusimaa', value: 1234567 },
 *     { region: 'Pirkanmaa', value: 534566 },
 *   ],
 * }, true);
 *
 * console.log(`PDF generated: ${response.filename} (${response.file_size_bytes} bytes)`);
 */
export async function exportPDFReport(
  request: PDFExportRequest,
  autoDownload: boolean = true
): Promise<PDFExportResponse> {
  const response = await apiClient.post<PDFExportResponse>('/export/pdf', request);

  if (autoDownload) {
    downloadPDF(response.pdf_data, response.filename);
  }

  return response;
}

/**
 * Trigger a browser download for a base64-encoded PDF.
 *
 * Creates a Blob from the base64 data, generates a download URL,
 * and programmatically triggers the download via a temporary anchor element.
 *
 * @param base64Data - Base64-encoded PDF file data
 * @param filename - Suggested filename for the download
 *
 * @example
 * downloadPDF(pdfResponse.pdf_data, pdfResponse.filename);
 */
export function downloadPDF(base64Data: string, filename: string): void {
  try {
    // Decode base64 to binary
    const binaryString = atob(base64Data);
    const bytes = new Uint8Array(binaryString.length);
    for (let i = 0; i < binaryString.length; i++) {
      bytes[i] = binaryString.charCodeAt(i);
    }

    // Create Blob and download URL
    const blob = new Blob([bytes], { type: 'application/pdf' });
    const url = URL.createObjectURL(blob);

    // Trigger download via temporary anchor element
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();

    // Cleanup
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  } catch (error) {
    console.error('Failed to download PDF:', error);
    throw new Error('Failed to download PDF file');
  }
}

// =============================================================================
// Mutation Hooks
// =============================================================================

/** Options for the PDF export mutation */
export interface ExportPDFOptions {
  /** Automatically download the PDF after generation (default: true) */
  autoDownload?: boolean;
}

/**
 * Hook to export a PDF report with automatic download.
 *
 * This mutation hook manages the export state (pending, error, success)
 * and optionally triggers an automatic download when the PDF is ready.
 *
 * @param exportOptions - Export configuration options
 * @param mutationOptions - Additional TanStack Query mutation options
 * @returns Mutation object with mutate function and state
 *
 * @example
 * const { mutate: exportPDF, isPending, error } = useExportPDF({
 *   autoDownload: true,
 * });
 *
 * // Trigger export
 * exportPDF({
 *   title: 'Regional Statistics Report',
 *   orientation: 'landscape',
 *   dataset_name: 'Väkiluku',
 *   filters: { year: 2023, region_level: 'maakunta' },
 *   chart_image: chartImageBase64,
 *   statistics_summary: tableRows,
 * });
 *
 * // Show loading state
 * if (isPending) return <Spinner />;
 * if (error) return <Error message={error.message} />;
 */
export function useExportPDF(
  exportOptions: ExportPDFOptions = {},
  mutationOptions?: Omit<UseMutationOptions<PDFExportResponse, Error, PDFExportRequest>, 'mutationFn'>
) {
  const { autoDownload = true } = exportOptions;

  return useMutation({
    mutationFn: (request: PDFExportRequest) =>
      exportPDFReport(request, autoDownload),
    ...mutationOptions,
  });
}
