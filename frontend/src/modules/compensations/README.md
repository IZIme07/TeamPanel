# Compensations Module

Expense compensation management module for TeamPanel.

## Components

### Compensations
Main screen with compensation list and filters.

### CompensationModal
Modal for creating/editing compensation requests.

**Fields:**
- Project (select)
- Category (select: Transport, Meals, Equipment, Software, Education, Other)
- Amount (number)
- Date (date picker)
- Description (textarea)
- Attachments (file upload)

### CompensationCard
Card component displaying compensation details with approval indicator.

### CompensationFilters
Filter panel for compensations list.

**Filters:**
- Date range (start/end)
- Project
- Status (Pending, Approved, Rejected, Paid)
- Category

## Usage

```tsx
import Compensations from '@/modules/compensations/Compensations';

// In router
<Route path="compensations" element={<Compensations />} />
```

## API Integration

Uses `useCompensations` hook for data fetching:
- `useCompensations()` - list all compensations
- `useCreateCompensation()` - create new compensation
- `useUpdateCompensation()` - update compensation
- `useApproveCompensation()` - approve compensation
- `useRejectCompensation()` - reject compensation
