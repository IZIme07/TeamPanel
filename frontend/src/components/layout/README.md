# Layout Components

Layout components for TeamPanel application structure.

## Components

### Header
Main application header with navigation and user menu.

```tsx
import { Header } from '@/components/layout';

<Header onToggleSidebar={() => setSidebarOpen(true)} />
```

### Sidebar
Sidebar navigation with collapsible menu.

```tsx
import { Sidebar } from '@/components/layout';

<Sidebar
  show={sidebarOpen}
  onClose={() => setSidebarOpen(false)}
  pendingTasks={5}
  pendingCompensations={2}
/>
```

### MainLayout
Main application layout wrapper.

```tsx
import { MainLayout } from '@/components/layout';

<Route path="/" element={<MainLayout />}>
  <Route index element={<Dashboard />} />
  <Route path="tasks" element={<Tasks />} />
  <Route path="reports" element={<Reports />} />
  <Route path="compensations" element={<Compensations />} />
</Route>
```

## Features

- Responsive design (mobile sidebar with offcanvas)
- Dark theme support
- User dropdown menu
- Navigation with active state highlighting
- Badge notifications for pending items
