/**
 * Central export point for all UI components.
 *
 * This module re-exports all reusable components used across the application.
 *
 * @example
 * import { TimeSlider, IndustryFilter, TableBrowser } from '@/components';
 */

// Time filtering components
export { TimeSlider } from './TimeSlider';
export type { TimeSliderProps } from './TimeSlider';

// Industry filtering components
export { IndustryFilter } from './IndustryFilter';
export type { IndustryFilterProps } from './IndustryFilter';

// Data visualization components
export { DataChart } from './DataChart';
export type { DataChartProps, ChartType, ChartDataPoint } from './DataChart';

// Map components
export { RegionMap } from './RegionMap';
export type { RegionMapProps } from './RegionMap';

// StatFin table browsing components
export { TableBrowser } from './TableBrowser';
export type { TableBrowserProps } from './TableBrowser';

// Fetch configuration components
export { FetchConfigForm } from './FetchConfigForm';
export type { FetchConfigFormProps } from './FetchConfigForm';
export { FetchConfigList } from './FetchConfigList';
export type { FetchConfigListProps } from './FetchConfigList';

// Dataset selection components
export { DatasetSelector, createDatasetColorMap, getDatasetColor, DATASET_COLORS } from './DatasetSelector';
export type { DatasetSelectorProps, DatasetColorMap } from './DatasetSelector';

// Filter panel components
export { FilterPanel } from './FilterPanel';
export type { FilterPanelProps } from './FilterPanel';

// Export components
export { ExportPDFButton } from './ExportPDFButton';
export type { ExportPDFButtonProps, PDFOrientation } from './ExportPDFButton';
