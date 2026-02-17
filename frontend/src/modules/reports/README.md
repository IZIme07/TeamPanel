# Reports Module

Weekly time reporting and analytics module for TeamPanel.

## Components

### Reports
Main screen with weekly reports list.

### WeeklyReportModal
Modal for creating/editing weekly time reports.

**Features:**
- 7-day grid (Monday to Sunday)
- Add multiple projects per day
- Track hours per project
- Description for each entry
- Total hours calculation
- Week start date selector

### ReportCard
Card component displaying report summary.

**Displays:**
- Week number
- Date range
- Total hours
- Projects involved
- Status badge

### Analytics
Analytics dashboard with charts and statistics.

**Features:**
- Period selector (Week, Month, Quarter, Year)
- Summary cards (Total Hours, Total Cost, Projects, Avg Rate)
- By Project table with progress bars
- By Category breakdown
- Period trend chart

## Usage

```tsx
import Reports from '@/modules/reports/Reports';
import Analytics from '@/modules/reports/Analytics';

// In router
<Route path="reports" element={<Reports />} />
<Route path="analytics" element={<Analytics />} />
```

## API Integration

Uses `useReports` hook for data fetching:
- `useReports()` - list all reports
- `useCreateReport()` - create new report
- `useUpdateReport()` - update report
- `useSubmitReport()` - submit report for approval
- `useAnalytics(period)` - get analytics data
- `useExportReport()` - export report (PDF/XLSX)
