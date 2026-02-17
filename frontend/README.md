# TeamPanel Frontend

React + TypeScript + Bootstrap 5 frontend application for TeamPanel.

## Tech Stack

- **React 18** - UI library
- **TypeScript** - Type safety
- **Bootstrap 5** - CSS framework
- **React Bootstrap** - Bootstrap components for React
- **React Router v6** - Routing
- **React Query (TanStack Query)** - Data fetching and caching
- **Axios** - HTTP client

## Project Structure

```
frontend/src/
├── components/
│   ├── ui/                    # Reusable UI components
│   │   ├── Modal.tsx          # Universal modal dialog
│   │   ├── Table.tsx          # Data table with sorting/pagination
│   │   ├── FilterPanel.tsx    # Filter panel component
│   │   ├── StatusBadge.tsx    # Status badge component
│   │   ├── ApprovalIndicator.tsx  # Approval workflow indicator
│   │   ├── LoadingSpinner.tsx # Loading spinner
│   │   ├── ErrorAlert.tsx     # Error alert component
│   │   ├── ConfirmDialog.tsx  # Confirmation dialog
│   │   └── index.ts
│   └── layout/                # Layout components
│       ├── Header.tsx         # Application header
│       ├── Sidebar.tsx        # Sidebar navigation
│       ├── MainLayout.tsx     # Main layout wrapper
│       └── index.ts
├── hooks/                     # Custom React hooks
│   ├── useAuth.ts            # Authentication hook
│   ├── useCompensations.ts   # Compensations data hook
│   ├── useReports.ts         # Reports data hook
│   ├── useTasks.ts           # Tasks data hook
│   └── index.ts
├── modules/                   # Feature modules
│   ├── compensations/
│   │   ├── Compensations.tsx      # Main screen
│   │   ├── CompensationModal.tsx  # Create/Edit modal
│   │   ├── CompensationCard.tsx   # Card component
│   │   └── CompensationFilters.tsx # Filters
│   ├── reports/
│   │   ├── Reports.tsx            # Main screen
│   │   ├── WeeklyReportModal.tsx  # Weekly report modal
│   │   ├── ReportCard.tsx         # Card component
│   │   └── Analytics.tsx          # Analytics dashboard
│   └── tasks/
│       ├── Tasks.tsx              # Main screen
│       ├── TaskModal.tsx          # Create/Edit modal
│       ├── TaskCard.tsx           # Card component
│       └── TimeLogModal.tsx       # Time logging modal
├── services/
│   └── api.ts               # API client and services
├── styles/
│   ├── darkTheme.ts         # Dark theme styles
│   ├── customStyles.ts      # Custom CSS styles
│   └── index.ts
├── App.tsx
└── main.tsx
```

## Getting Started

### Prerequisites

- Node.js 18+
- npm or yarn

### Installation

```bash
cd frontend
npm install
```

### Development

```bash
npm run dev
```

### Build

```bash
npm run build
```

### Environment Variables

Create `.env` file in the frontend directory:

```env
VITE_API_BASE_URL=http://localhost:3000/api
```

## Features

### UI Components

- **Modal** - Universal modal with customizable header, body, footer
- **Table** - Data table with sorting, pagination, customizable columns
- **FilterPanel** - Search, date range, and select filters
- **StatusBadge** - Predefined status badges with colors
- **ApprovalIndicator** - Visual approval workflow progress
- **LoadingSpinner** - Loading states
- **ErrorAlert** - Error display with retry option
- **ConfirmDialog** - Confirmation dialogs

### Layout

- Responsive header with navigation
- Collapsible sidebar (mobile offcanvas)
- Dark theme support
- User dropdown menu

### Modules

#### Tasks
- Task CRUD operations
- Time logging
- Status and priority management
- Filter and search

#### Reports
- Weekly time reports
- 7-day grid (Mon-Sun)
- Multiple projects per day
- Analytics dashboard

#### Compensations
- Expense compensation requests
- Approval workflow (3 levels)
- File attachments
- Category management

## API Integration

All API calls use Axios with JWT authentication:

```typescript
import { tasksApi, compensationsApi, reportsApi } from '@/services/api';

// Tasks
const tasks = await tasksApi.list();
await tasksApi.create({ title: 'New Task', projectId: '1' });

// Compensations
const compensations = await compensationsApi.list();
await compensationsApi.approve(id, 'teamLead');

// Reports
const reports = await reportsApi.list();
const analytics = await reportsApi.getAnalytics('month');
```

## State Management

- **React Query** for server state (data fetching, caching, synchronization)
- **Local state** for UI state (modals, filters, forms)

## Dark Theme

Enable dark theme by setting data attribute:

```typescript
import { useDarkTheme } from '@/styles';

const { toggleDarkTheme, initTheme } = useDarkTheme();

// Initialize on app start
initTheme();

// Toggle theme
toggleDarkTheme();
```

## Code Style

- TypeScript strict mode
- Functional components with hooks
- Named exports for components
- Interface for props and types

## Testing

```bash
npm run test
```

## Linting

```bash
npm run lint
```
