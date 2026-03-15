/**
 * Export PDF button component with orientation selector.
 *
 * This component provides:
 * - One-click PDF export from current analysis view
 * - Orientation selector (landscape/portrait)
 * - Loading state during PDF generation
 * - Error handling with user-friendly messages
 * - Automatic download of generated PDF
 * - Integration with FilterContext for metadata
 *
 * Used in Dashboard and MapView pages to export professional reports
 * with charts, maps, data tables, and filter metadata.
 *
 * @example
 * // Basic usage with chart data
 * <ExportPDFButton
 *   title="Regional Population Analysis"
 *   chartData={statistics}
 *   datasetName="Väkiluku"
 * />
 *
 * @example
 * // With custom chart ref for image capture
 * <ExportPDFButton
 *   title="Industry Statistics"
 *   chartData={statistics}
 *   chartRef={chartContainerRef}
 *   datasetName="Yritykset"
 *   defaultOrientation="landscape"
 * />
 *
 * @example
 * // With map image for MapView
 * <ExportPDFButton
 *   title="Regional Map View"
 *   mapImage={mapBase64}
 *   datasetName="Väkiluku"
 * />
 */

import { useState, useCallback, type RefObject } from 'react';
import { useExportPDF } from '../api/export';
import { useFilterContext } from '../context/FilterContext';
import {
  serializeFiltersForExport,
  formatStatisticsForPDF,
  captureChartFromRef,
} from '../utils/exportHelpers';
import type { StatisticResponse } from '../types/api';

// =============================================================================
// Types
// =============================================================================

/** Orientation options for PDF layout */
export type PDFOrientation = 'landscape' | 'portrait';

/** Props for the ExportPDFButton component */
export interface ExportPDFButtonProps {
  /** Report title displayed in PDF header */
  title: string;
  /** Name of the dataset being analyzed */
  datasetName?: string | null;
  /** Statistics data for summary table */
  chartData?: StatisticResponse[];
  /** React ref to chart container element for image capture */
  chartRef?: RefObject<HTMLDivElement>;
  /** Pre-captured chart image as base64 */
  chartImage?: string | null;
  /** Pre-captured map image as base64 */
  mapImage?: string | null;
  /** Default orientation selection */
  defaultOrientation?: PDFOrientation;
  /** Custom header text for institutional branding */
  customHeader?: string | null;
  /** Whether the button is disabled */
  disabled?: boolean;
  /** Button size variant */
  size?: 'sm' | 'md' | 'lg';
  /** Whether to show orientation selector */
  showOrientationSelector?: boolean;
  /** Compact mode for smaller containers */
  compact?: boolean;
  /** Custom button label */
  label?: string;
  /** Callback when export succeeds */
  onExportSuccess?: (filename: string) => void;
  /** Callback when export fails */
  onExportError?: (error: Error) => void;
}

// =============================================================================
// Constants
// =============================================================================

const ORIENTATION_OPTIONS: { value: PDFOrientation; label: string; icon: string }[] = [
  { value: 'landscape', label: 'Landscape', icon: '󰃝' },
  { value: 'portrait', label: 'Portrait', icon: '󰃟' },
];

const SIZE_STYLES = {
  sm: {
    padding: 'var(--spacing-1) var(--spacing-2)',
    fontSize: 'var(--font-size-sm)',
  },
  md: {
    padding: 'var(--spacing-2) var(--spacing-3)',
    fontSize: 'var(--font-size-base)',
  },
  lg: {
    padding: 'var(--spacing-3) var(--spacing-4)',
    fontSize: 'var(--font-size-lg)',
  },
};

// =============================================================================
// Styles
// =============================================================================

const styles = {
  container: {
    display: 'flex',
    flexDirection: 'column' as const,
    gap: 'var(--spacing-2)',
    position: 'relative' as const,
  },
  buttonGroup: {
    display: 'flex',
    gap: 'var(--spacing-2)',
    alignItems: 'center',
  },
  button: {
    display: 'flex',
    alignItems: 'center',
    gap: 'var(--spacing-2)',
    borderRadius: 'var(--radius)',
    border: '1px solid var(--color-primary)',
    backgroundColor: 'var(--color-primary)',
    color: 'var(--color-white)',
    cursor: 'pointer',
    transition: 'all var(--transition-fast)',
    fontWeight: 500,
    whiteSpace: 'nowrap' as const,
  },
  buttonHover: {
    backgroundColor: 'var(--color-primary-dark, #1e40af)',
    transform: 'translateY(-1px)',
    boxShadow: 'var(--shadow-md)',
  },
  buttonDisabled: {
    opacity: 0.5,
    cursor: 'not-allowed',
    backgroundColor: 'var(--color-gray-300)',
    borderColor: 'var(--color-gray-300)',
  },
  buttonLoading: {
    cursor: 'wait',
    opacity: 0.8,
  },
  icon: {
    fontSize: '1.25em',
    display: 'flex',
    alignItems: 'center',
  },
  spinner: {
    display: 'inline-block',
    width: '1em',
    height: '1em',
    border: '2px solid currentColor',
    borderRadius: '50%',
    borderTopColor: 'transparent',
    animation: 'spin 0.6s linear infinite',
  },
  orientationSelector: {
    display: 'flex',
    gap: '1px',
    backgroundColor: 'var(--color-gray-200)',
    borderRadius: 'var(--radius)',
    padding: '2px',
    border: '1px solid var(--color-gray-300)',
  },
  orientationButton: {
    padding: 'var(--spacing-1) var(--spacing-2)',
    fontSize: 'var(--font-size-sm)',
    borderRadius: 'calc(var(--radius) - 2px)',
    border: 'none',
    backgroundColor: 'transparent',
    color: 'var(--color-gray-600)',
    cursor: 'pointer',
    transition: 'all var(--transition-fast)',
    fontWeight: 500,
    display: 'flex',
    alignItems: 'center',
    gap: 'var(--spacing-1)',
  },
  orientationButtonActive: {
    backgroundColor: 'var(--color-white)',
    color: 'var(--color-primary)',
    boxShadow: 'var(--shadow-sm)',
  },
  orientationButtonHover: {
    color: 'var(--color-gray-800)',
  },
  error: {
    padding: 'var(--spacing-2) var(--spacing-3)',
    backgroundColor: 'var(--color-error-50, #fef2f2)',
    color: 'var(--color-error, #ef4444)',
    borderRadius: 'var(--radius)',
    fontSize: 'var(--font-size-sm)',
    border: '1px solid var(--color-error-200, #fecaca)',
    display: 'flex',
    alignItems: 'center',
    gap: 'var(--spacing-2)',
  },
  errorIcon: {
    fontSize: '1.25em',
  },
  compact: {
    container: {
      gap: 'var(--spacing-1)',
    },
    buttonGroup: {
      gap: 'var(--spacing-1)',
    },
  },
};

// Add keyframes for spinner animation
const spinnerKeyframes = `
@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
`;

// =============================================================================
// Component
// =============================================================================

/**
 * Export PDF button with orientation selector and loading states.
 *
 * Handles the complete PDF export workflow:
 * 1. Captures chart/map image (if chartRef provided)
 * 2. Formats statistics data for summary table
 * 3. Serializes filter state for metadata
 * 4. Calls backend PDF generation API
 * 5. Automatically downloads the generated PDF
 *
 * Shows loading spinner during generation and error messages on failure.
 */
export function ExportPDFButton({
  title,
  datasetName = null,
  chartData = [],
  chartRef,
  chartImage,
  mapImage,
  defaultOrientation = 'landscape',
  customHeader = null,
  disabled = false,
  size = 'md',
  showOrientationSelector = true,
  compact = false,
  label = 'Export PDF',
  onExportSuccess,
  onExportError,
}: ExportPDFButtonProps) {
  // ---------------------------------------------------------------------------
  // State
  // ---------------------------------------------------------------------------

  const [orientation, setOrientation] = useState<PDFOrientation>(defaultOrientation);
  const [error, setError] = useState<string | null>(null);
  const [isHovered, setIsHovered] = useState(false);

  // ---------------------------------------------------------------------------
  // Context
  // ---------------------------------------------------------------------------

  const { filters } = useFilterContext();

  // ---------------------------------------------------------------------------
  // Mutations
  // ---------------------------------------------------------------------------

  const { mutate: exportPDF, isPending } = useExportPDF(
    { autoDownload: true },
    {
      onSuccess: (response) => {
        setError(null);
        if (onExportSuccess) {
          onExportSuccess(response.filename);
        }
      },
      onError: (err) => {
        const errorMessage = err instanceof Error ? err.message : 'Failed to generate PDF';
        setError(errorMessage);
        if (onExportError) {
          onExportError(err instanceof Error ? err : new Error(errorMessage));
        }
      },
    }
  );

  // ---------------------------------------------------------------------------
  // Handlers
  // ---------------------------------------------------------------------------

  const handleExport = useCallback(async () => {
    try {
      setError(null);

      // Capture chart image if ref provided and no pre-captured image
      let capturedChartImage = chartImage;
      if (!capturedChartImage && chartRef?.current) {
        try {
          capturedChartImage = await captureChartFromRef(chartRef);
        } catch (captureError) {
          console.warn('Failed to capture chart image:', captureError);
          // Continue without image - backend will handle missing image
        }
      }

      // Format statistics data for summary table
      const statisticsSummary = formatStatisticsForPDF(chartData);

      // Serialize filters for metadata
      const filterMetadata = serializeFiltersForExport(filters);

      // Build export request
      exportPDF({
        title,
        orientation,
        dataset_name: datasetName,
        filters: filterMetadata,
        chart_image: capturedChartImage,
        map_image: mapImage,
        statistics_summary: statisticsSummary,
        custom_header: customHeader,
      });
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to prepare export';
      setError(errorMessage);
      if (onExportError) {
        onExportError(err instanceof Error ? err : new Error(errorMessage));
      }
    }
  }, [
    title,
    orientation,
    datasetName,
    chartData,
    chartRef,
    chartImage,
    mapImage,
    customHeader,
    filters,
    exportPDF,
    onExportError,
  ]);

  const handleOrientationChange = useCallback((newOrientation: PDFOrientation) => {
    setOrientation(newOrientation);
    setError(null); // Clear errors when changing orientation
  }, []);

  // ---------------------------------------------------------------------------
  // Computed styles
  // ---------------------------------------------------------------------------

  const containerStyle = compact
    ? { ...styles.container, ...styles.compact.container }
    : styles.container;

  const buttonGroupStyle = compact
    ? { ...styles.buttonGroup, ...styles.compact.buttonGroup }
    : styles.buttonGroup;

  const sizeStyle = SIZE_STYLES[size];

  const buttonStyle = {
    ...styles.button,
    ...sizeStyle,
    ...(isHovered && !disabled && !isPending ? styles.buttonHover : {}),
    ...(disabled ? styles.buttonDisabled : {}),
    ...(isPending ? styles.buttonLoading : {}),
  };

  const isDisabled = disabled || isPending;

  // ---------------------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------------------

  return (
    <>
      <style>{spinnerKeyframes}</style>
      <div style={containerStyle}>
        <div style={buttonGroupStyle}>
          {/* Export Button */}
          <button
            style={buttonStyle}
            onClick={handleExport}
            disabled={isDisabled}
            onMouseEnter={() => setIsHovered(true)}
            onMouseLeave={() => setIsHovered(false)}
            title={isDisabled ? undefined : `Export ${title} as PDF (${orientation})`}
          >
            <span style={styles.icon}>
              {isPending ? <span style={styles.spinner} /> : '󰈙'}
            </span>
            <span>{isPending ? 'Generating...' : label}</span>
          </button>

          {/* Orientation Selector */}
          {showOrientationSelector && (
            <div style={styles.orientationSelector}>
              {ORIENTATION_OPTIONS.map((option) => {
                const isActive = orientation === option.value;
                const orientationButtonStyle = {
                  ...styles.orientationButton,
                  ...(isActive ? styles.orientationButtonActive : {}),
                };

                return (
                  <button
                    key={option.value}
                    style={orientationButtonStyle}
                    onClick={() => handleOrientationChange(option.value)}
                    disabled={isPending}
                    title={option.label}
                    onMouseEnter={(e) => {
                      if (!isActive && !isPending) {
                        (e.currentTarget as HTMLButtonElement).style.color =
                          styles.orientationButtonHover.color;
                      }
                    }}
                    onMouseLeave={(e) => {
                      if (!isActive) {
                        (e.currentTarget as HTMLButtonElement).style.color =
                          styles.orientationButton.color;
                      }
                    }}
                  >
                    <span style={styles.icon}>{option.icon}</span>
                    {!compact && <span>{option.label}</span>}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Error Message */}
        {error && (
          <div style={styles.error} role="alert">
            <span style={styles.errorIcon}>⚠</span>
            <span>{error}</span>
          </div>
        )}
      </div>
    </>
  );
}
