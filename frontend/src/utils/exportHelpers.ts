/**
 * Export helper utilities for chart and filter serialization.
 *
 * This module provides:
 * - Chart data serialization to CSV and JSON formats
 * - Chart image capture from DOM elements
 * - Filter state serialization for export metadata
 * - Statistics data formatting for PDF export
 * - Human-readable filter summaries
 *
 * Used by PDF export and data download features to prepare visualization
 * data and metadata for export operations.
 *
 * @example
 * // Serialize chart data to CSV
 * const csv = serializeChartToCSV(chartData, 'Population by Year');
 * downloadCSV(csv, 'population-data.csv');
 *
 * @example
 * // Capture chart as image
 * const imageBase64 = await captureChartImage(chartRef);
 *
 * @example
 * // Format filters for PDF export
 * const filterSummary = serializeFiltersForExport(filters);
 */

import type { FilterState } from '../context/FilterContext';
import type { ChartDataPoint } from '../components/DataChart';
import type { StatisticResponse } from '../types/api';

// =============================================================================
// Types
// =============================================================================

/** Options for CSV serialization */
export interface CSVSerializeOptions {
  /** Include header row with column names */
  includeHeaders?: boolean;
  /** Field delimiter (default: ',') */
  delimiter?: string;
  /** Decimal separator (default: '.') */
  decimalSeparator?: string;
  /** Include metadata header comments */
  includeMetadata?: boolean;
}

/** Options for chart image capture */
export interface ChartCaptureOptions {
  /** Image format: 'png' or 'jpeg' */
  format?: 'png' | 'jpeg';
  /** Image quality for JPEG (0-1) */
  quality?: number;
  /** Background color (default: white) */
  backgroundColor?: string;
  /** Scale factor for higher resolution (default: 2) */
  scale?: number;
}

/** Formatted filter summary for display */
export interface FilterSummary {
  /** Human-readable filter label */
  label: string;
  /** Formatted filter value */
  value: string;
  /** Original filter key */
  key: string;
}

// =============================================================================
// Chart Data Serialization
// =============================================================================

/**
 * Serialize chart data to CSV format.
 *
 * Converts chart data points to a CSV string with configurable formatting.
 * Useful for exporting chart data for external analysis tools.
 *
 * @param data - Chart data points to serialize
 * @param title - Optional title for metadata header
 * @param options - CSV formatting options
 * @returns CSV string
 *
 * @example
 * const csv = serializeChartToCSV(chartData, 'Regional Population 2020-2023');
 * // Output:
 * // # Regional Population 2020-2023
 * // # Generated: 2024-03-15T10:30:00Z
 * // Period,Value,Count
 * // "2020",1234567,1
 * // "2021",1245678,1
 */
export function serializeChartToCSV(
  data: ChartDataPoint[],
  title?: string,
  options: CSVSerializeOptions = {}
): string {
  const {
    includeHeaders = true,
    delimiter = ',',
    decimalSeparator = '.',
    includeMetadata = true,
  } = options;

  const lines: string[] = [];

  // Add metadata header
  if (includeMetadata) {
    if (title) {
      lines.push(`# ${title}`);
    }
    lines.push(`# Generated: ${new Date().toISOString()}`);
    lines.push('');
  }

  // Add column headers
  if (includeHeaders) {
    const headers = ['Period', 'Value', 'Count'];
    // Check if we have comparison data
    const hasComparison = data.some((d) => d.value2 !== undefined && d.value2 !== null);
    if (hasComparison) {
      headers.splice(2, 0, 'Comparison Value');
    }
    lines.push(headers.map((h) => `"${h}"`).join(delimiter));
  }

  // Add data rows
  for (const point of data) {
    const row: (string | number)[] = [
      `"${point.period}"`,
      formatNumberForCSV(point.value, decimalSeparator),
    ];

    // Add comparison value if present
    if (point.value2 !== undefined && point.value2 !== null) {
      row.push(formatNumberForCSV(point.value2, decimalSeparator));
    }

    row.push(point.count);
    lines.push(row.join(delimiter));
  }

  return lines.join('\n');
}

/**
 * Serialize chart data to JSON format.
 *
 * Converts chart data to a structured JSON string with metadata.
 * Useful for programmatic export and data interchange.
 *
 * @param data - Chart data points to serialize
 * @param metadata - Optional metadata to include
 * @returns JSON string
 *
 * @example
 * const json = serializeChartToJSON(chartData, {
 *   title: 'Population Trend',
 *   dataset: 'vakiluku',
 *   exported_at: new Date().toISOString(),
 * });
 */
export function serializeChartToJSON(
  data: ChartDataPoint[],
  metadata?: Record<string, unknown>
): string {
  const exportData = {
    metadata: {
      exported_at: new Date().toISOString(),
      record_count: data.length,
      ...metadata,
    },
    data,
  };

  return JSON.stringify(exportData, null, 2);
}

/**
 * Format a number for CSV export with configurable decimal separator.
 */
function formatNumberForCSV(
  value: number | null,
  decimalSeparator: string = '.'
): string {
  if (value === null) return '';
  const formatted = value.toString();
  return decimalSeparator === '.' ? formatted : formatted.replace('.', decimalSeparator);
}

// =============================================================================
// Chart Image Capture
// =============================================================================

/**
 * Capture a chart element as a base64-encoded image.
 *
 * Uses html2canvas to render the chart element to an image. The image can
 * be used for PDF export or standalone image downloads.
 *
 * Note: This function requires html2canvas library to be installed.
 * If not available, it will throw an error.
 *
 * @param element - DOM element containing the chart
 * @param options - Image capture options
 * @returns Base64-encoded image data (without data URI prefix)
 * @throws Error if html2canvas is not available or capture fails
 *
 * @example
 * const chartElement = document.getElementById('my-chart');
 * const imageBase64 = await captureChartImage(chartElement, {
 *   format: 'png',
 *   scale: 2,
 *   backgroundColor: '#ffffff',
 * });
 */
export async function captureChartImage(
  element: HTMLElement,
  options: ChartCaptureOptions = {}
): Promise<string> {
  const {
    format = 'png',
    quality = 0.95,
    backgroundColor = '#ffffff',
    scale = 2,
  } = options;

  try {
    // Dynamically import html2canvas to avoid bundling if not used
    // @ts-expect-error html2canvas is an optional dependency
    const html2canvas = (await import('html2canvas')).default;

    const canvas = await html2canvas(element, {
      backgroundColor,
      scale,
      logging: false,
      useCORS: true,
    });

    // Convert canvas to base64
    const mimeType = format === 'jpeg' ? 'image/jpeg' : 'image/png';
    const dataUrl = canvas.toDataURL(mimeType, quality);

    // Remove data URI prefix to get pure base64
    const base64Data = dataUrl.split(',')[1];
    return base64Data;
  } catch (error) {
    console.error('Failed to capture chart image:', error);
    throw new Error('Failed to capture chart image. Ensure html2canvas is installed.');
  }
}

/**
 * Capture a chart from a React ref.
 *
 * Convenience wrapper around captureChartImage for use with React refs.
 *
 * @param chartRef - React ref to chart container element
 * @param options - Image capture options
 * @returns Base64-encoded image data
 * @throws Error if ref is not attached or capture fails
 *
 * @example
 * const chartRef = useRef<HTMLDivElement>(null);
 * // ... render chart with ref={chartRef}
 * const imageBase64 = await captureChartFromRef(chartRef);
 */
export async function captureChartFromRef(
  chartRef: React.RefObject<HTMLElement>,
  options: ChartCaptureOptions = {}
): Promise<string> {
  if (!chartRef.current) {
    throw new Error('Chart ref is not attached to an element');
  }

  return captureChartImage(chartRef.current, options);
}

// =============================================================================
// Filter Serialization
// =============================================================================

/**
 * Serialize filter state to a human-readable summary.
 *
 * Converts filter state to an array of labeled filter values suitable
 * for display in PDFs or export metadata.
 *
 * @param filters - Current filter state
 * @returns Array of filter summaries
 *
 * @example
 * const summary = serializeFiltersToSummary(filters);
 * // [
 * //   { label: 'Year', value: '2023', key: 'year' },
 * //   { label: 'Region Level', value: 'Maakunta', key: 'regionLevel' },
 * //   { label: 'Region', value: 'Uusimaa (01)', key: 'regionCode' },
 * // ]
 */
export function serializeFiltersToSummary(filters: FilterState): FilterSummary[] {
  const summary: FilterSummary[] = [];

  // Time filters
  if (filters.year !== null) {
    summary.push({
      label: 'Year',
      value: filters.year.toString(),
      key: 'year',
    });
  }

  if (filters.yearFrom !== null || filters.yearTo !== null) {
    const from = filters.yearFrom ?? '—';
    const to = filters.yearTo ?? '—';
    summary.push({
      label: 'Year Range',
      value: `${from} – ${to}`,
      key: 'yearRange',
    });
  }

  if (filters.quarter !== null) {
    summary.push({
      label: 'Quarter',
      value: `Q${filters.quarter}`,
      key: 'quarter',
    });
  }

  if (filters.month !== null) {
    const monthNames = [
      'January', 'February', 'March', 'April', 'May', 'June',
      'July', 'August', 'September', 'October', 'November', 'December',
    ];
    summary.push({
      label: 'Month',
      value: monthNames[filters.month - 1] || filters.month.toString(),
      key: 'month',
    });
  }

  if (filters.timeResolution !== 'year') {
    summary.push({
      label: 'Time Resolution',
      value: capitalizeFirst(filters.timeResolution),
      key: 'timeResolution',
    });
  }

  // Geographic filters
  if (filters.regionLevel !== null) {
    summary.push({
      label: 'Region Level',
      value: capitalizeFirst(filters.regionLevel),
      key: 'regionLevel',
    });
  }

  if (filters.regionCode !== null) {
    summary.push({
      label: 'Region',
      value: filters.regionCode,
      key: 'regionCode',
    });
  }

  // Industry filters
  if (filters.industryLevel !== null) {
    summary.push({
      label: 'Industry Level',
      value: capitalizeFirst(filters.industryLevel),
      key: 'industryLevel',
    });
  }

  if (filters.industryCode !== null) {
    summary.push({
      label: 'Industry',
      value: filters.industryCode,
      key: 'industryCode',
    });
  }

  // Dataset filters
  if (filters.datasetId !== null) {
    summary.push({
      label: 'Dataset',
      value: filters.datasetId,
      key: 'datasetId',
    });
  }

  if (filters.datasetIds.length > 0) {
    summary.push({
      label: 'Datasets',
      value: filters.datasetIds.join(', '),
      key: 'datasetIds',
    });
  }

  if (filters.valueLabel !== null) {
    summary.push({
      label: 'Value Label',
      value: filters.valueLabel,
      key: 'valueLabel',
    });
  }

  return summary;
}

/**
 * Serialize filter state to a flat key-value object for PDF export.
 *
 * Converts filter state to a simple object with string keys and values,
 * suitable for the PDFExportRequest.filters field.
 *
 * @param filters - Current filter state
 * @returns Flat object with filter key-value pairs
 *
 * @example
 * const exportFilters = serializeFiltersForExport(filters);
 * // { year: 2023, region_level: 'maakunta', region_code: '01' }
 */
export function serializeFiltersForExport(
  filters: FilterState
): Record<string, string | number | null> {
  const exportFilters: Record<string, string | number | null> = {};

  // Time filters
  if (filters.year !== null) exportFilters.year = filters.year;
  if (filters.yearFrom !== null) exportFilters.year_from = filters.yearFrom;
  if (filters.yearTo !== null) exportFilters.year_to = filters.yearTo;
  if (filters.quarter !== null) exportFilters.quarter = filters.quarter;
  if (filters.month !== null) exportFilters.month = filters.month;
  if (filters.timeResolution !== 'year') {
    exportFilters.time_resolution = filters.timeResolution;
  }

  // Geographic filters
  if (filters.regionCode !== null) exportFilters.region_code = filters.regionCode;
  if (filters.regionLevel !== null) exportFilters.region_level = filters.regionLevel;

  // Industry filters
  if (filters.industryCode !== null) exportFilters.industry_code = filters.industryCode;
  if (filters.industryLevel !== null) exportFilters.industry_level = filters.industryLevel;

  // Dataset filters
  if (filters.datasetId !== null) exportFilters.dataset_id = filters.datasetId;
  if (filters.datasetIds.length > 0) {
    exportFilters.dataset_ids = filters.datasetIds.join(',');
  }
  if (filters.valueLabel !== null) exportFilters.value_label = filters.valueLabel;

  return exportFilters;
}

// =============================================================================
// Statistics Data Formatting
// =============================================================================

/**
 * Format statistics data for PDF export table.
 *
 * Converts raw statistics data to a structured table format suitable for
 * PDF export. Groups and aggregates data by specified dimensions.
 *
 * @param data - Statistics data to format
 * @param columns - Column definitions for the table
 * @returns Array of row objects with column values
 *
 * @example
 * const tableData = formatStatisticsForPDF(statistics, [
 *   { key: 'year', label: 'Year' },
 *   { key: 'region_name', label: 'Region' },
 *   { key: 'value', label: 'Population', format: 'number' },
 * ]);
 * // [
 * //   { Year: '2023', Region: 'Uusimaa', Population: '1,234,567' },
 * //   { Year: '2023', Region: 'Pirkanmaa', Population: '534,566' },
 * // ]
 */
export function formatStatisticsForPDF(
  data: StatisticResponse[],
  options: {
    /** Include year column */
    includeYear?: boolean;
    /** Include region column */
    includeRegion?: boolean;
    /** Include industry column */
    includeIndustry?: boolean;
    /** Include value label column */
    includeValueLabel?: boolean;
    /** Maximum number of rows to include */
    maxRows?: number;
  } = {}
): Array<Record<string, unknown>> {
  const {
    includeYear = true,
    includeRegion = true,
    includeIndustry = false,
    includeValueLabel = false,
    maxRows = 100,
  } = options;

  const rows: Array<Record<string, unknown>> = [];

  for (const stat of data.slice(0, maxRows)) {
    const row: Record<string, unknown> = {};

    if (includeYear) {
      let period = stat.year.toString();
      if (stat.quarter !== null) period += ` Q${stat.quarter}`;
      if (stat.month !== null) period += ` M${stat.month}`;
      row.Period = period;
    }

    if (includeRegion && stat.region_code !== null) {
      row.Region = stat.region_code;
    }

    if (includeIndustry && stat.industry_code !== null) {
      row.Industry = stat.industry_code;
    }

    if (includeValueLabel && stat.value_label !== null) {
      row.Measure = stat.value_label;
    }

    row.Value = stat.value !== null ? formatNumber(stat.value) : '—';

    if (stat.unit !== null) {
      row.Unit = stat.unit;
    }

    rows.push(row);
  }

  return rows;
}

/**
 * Format a number for display with locale-aware formatting.
 *
 * @param value - Number to format
 * @param locale - Locale for formatting (default: 'fi-FI')
 * @returns Formatted number string
 */
export function formatNumber(value: number, locale: string = 'fi-FI'): string {
  return value.toLocaleString(locale, {
    maximumFractionDigits: 2,
  });
}

/**
 * Capitalize the first letter of a string.
 */
function capitalizeFirst(str: string): string {
  if (!str) return str;
  return str.charAt(0).toUpperCase() + str.slice(1);
}

// =============================================================================
// CSV Download Utility
// =============================================================================

/**
 * Trigger a browser download for CSV data.
 *
 * Creates a Blob from the CSV string and triggers a download via a
 * temporary anchor element.
 *
 * @param csvData - CSV string to download
 * @param filename - Suggested filename for the download
 *
 * @example
 * const csv = serializeChartToCSV(chartData);
 * downloadCSV(csv, 'population-data.csv');
 */
export function downloadCSV(csvData: string, filename: string): void {
  try {
    // Create Blob and download URL
    const blob = new Blob([csvData], { type: 'text/csv;charset=utf-8;' });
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
    console.error('Failed to download CSV:', error);
    throw new Error('Failed to download CSV file');
  }
}

/**
 * Trigger a browser download for JSON data.
 *
 * Creates a Blob from the JSON string and triggers a download via a
 * temporary anchor element.
 *
 * @param jsonData - JSON string to download
 * @param filename - Suggested filename for the download
 *
 * @example
 * const json = serializeChartToJSON(chartData);
 * downloadJSON(json, 'population-data.json');
 */
export function downloadJSON(jsonData: string, filename: string): void {
  try {
    // Create Blob and download URL
    const blob = new Blob([jsonData], { type: 'application/json;charset=utf-8;' });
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
    console.error('Failed to download JSON:', error);
    throw new Error('Failed to download JSON file');
  }
}
