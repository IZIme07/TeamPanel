# Custom Hooks

React hooks for TeamPanel application.

## Authentication

### useAuth
Hook for authentication state and actions.

```tsx
import { useAuth } from '@/hooks';

const { user, isAuthenticated, isLoading, login, logout } = useAuth();

// Login
await login({ email, password });

// Logout
logout();
```

**Returns:**
- `user` - Current user object
- `isAuthenticated` - Boolean auth state
- `isLoading` - Loading state
- `error` - Error object
- `login(credentials)` - Login function
- `logout()` - Logout function
- `updateUser(updates)` - Update user data
- `checkAuth()` - Re-check authentication

## Compensations

### useCompensations
Fetch all compensations.

```tsx
const { data, isLoading, error, refetch } = useCompensations();
```

### useCreateCompensation
Create new compensation.

```tsx
const mutation = useCreateCompensation();
await mutation.mutateAsync({ projectId, category, amount, date, description });
```

### useApproveCompensation / useRejectCompensation
Approve or reject compensation.

```tsx
const approve = useApproveCompensation();
await approve.mutateAsync({ id: '123', approver: 'teamLead' });
```

## Reports

### useReports
Fetch all weekly reports.

```tsx
const { data, isLoading, error } = useReports();
```

### useAnalytics
Fetch analytics data.

```tsx
const { data } = useAnalytics('month'); // 'week' | 'month' | 'quarter' | 'year'
```

### useSubmitReport
Submit report for approval.

```tsx
const submit = useSubmitReport();
await submit.mutateAsync(reportId);
```

## Tasks

### useTasks
Fetch all tasks.

```tsx
const { data, isLoading, error } = useTasks();
```

### useLogTime
Log time to a task.

```tsx
const logTime = useLogTime();
await logTime.mutateAsync({
  taskId: '123',
  date: '2026-02-17',
  hours: 4,
  description: 'Development work'
});
```

### useGetTimeLogs
Get time logs for a task.

```tsx
const { data: timeLogs } = useGetTimeLogs(taskId, enabled);
```

## React Query Configuration

All hooks use React Query with:
- Automatic caching
- Background refetching
- Invalidation on mutations
- Configurable stale times
