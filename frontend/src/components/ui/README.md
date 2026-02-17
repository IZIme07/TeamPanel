# UI Components

Reusable UI components for TeamPanel application.

## Components

### Modal
Universal modal dialog with customizable header, body, and footer.

```tsx
import { Modal } from '@/components/ui';

<Modal
  show={isOpen}
  onHide={() => setIsOpen(false)}
  title="Modal Title"
  size="md"
>
  <p>Modal content here</p>
</Modal>
```

### Table
Data table with sorting, pagination, and customizable columns.

```tsx
import { Table, TableColumn } from '@/components/ui';

const columns: TableColumn<User>[] = [
  { key: 'name', title: 'Name', sortable: true },
  { key: 'email', title: 'Email' },
  { 
    key: 'actions', 
    title: 'Actions',
    render: (item) => <Button>Edit</Button>
  },
];

<Table data={users} columns={columns} pageSize={10} />
```

### FilterPanel
Filter panel with search, date range, and select filters.

```tsx
import { FilterPanel } from '@/components/ui';

<FilterPanel
  config={{
    search: { onSearch: (value) => setSearch(value) },
    dateRange: { onDateChange: (start, end) => setDates(start, end) },
    selects: [
      { key: 'status', label: 'Status', options: [...], value: '', onChange: setStatus }
    ],
  }}
/>
```

### StatusBadge
Status badge with predefined colors.

```tsx
import { StatusBadge } from '@/components/ui';

<StatusBadge status="approved" />
<StatusBadge status="pending" />
<StatusBadge status="rejected" />
```

### ApprovalIndicator
Approval workflow indicator showing progress through approval steps.

```tsx
import { ApprovalIndicator } from '@/components/ui';

<ApprovalIndicator
  steps={[
    { id: 1, name: 'Team Lead', status: 'approved' },
    { id: 2, name: 'PM', status: 'pending' },
    { id: 3, name: 'Finance', status: 'pending' },
  ]}
/>
```

### LoadingSpinner
Loading spinner component.

```tsx
import { LoadingSpinner } from '@/components/ui';

<LoadingSpinner fullscreen text="Loading..." />
```

### ErrorAlert
Error alert component with optional retry.

```tsx
import { ErrorAlert } from '@/components/ui';

<ErrorAlert
  error={error}
  onRetry={refetch}
  showRetry
/>
```

### ConfirmDialog
Confirmation dialog for destructive actions.

```tsx
import { ConfirmDialog } from '@/components/ui';

<ConfirmDialog
  show={showConfirm}
  message="Are you sure?"
  onConfirm={handleDelete}
  onCancel={() => setShowConfirm(false)}
/>
```
