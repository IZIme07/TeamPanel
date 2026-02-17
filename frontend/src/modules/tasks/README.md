# Tasks Module - Kanban Board

Task management and time logging module with Kanban board for TeamPanel.

## Design

Dark theme with glass panel effects, following the design system:
- Primary color: `#066bf9`
- Background dark: `#0f1723`
- Surface dark: `#182435`
- Surface highlight: `#21324a`
- Border dark: `#2f486a`

## Components

### Tasks (Kanban Board)
Main screen with Kanban board layout.

**Features:**
- 6 Columns: Backlog, To Do, In Progress, In Review, Done, Blocked
- Drag & Drop support for moving tasks between columns
- Search functionality
- Task count per column
- Glass panel effect on columns
- Hover animations on cards

### TaskCard
Card component displaying task details in Kanban style.

**Displays:**
- Category badge (Frontend, Backend, Design, Bug Fix, Feature)
- Priority badge (Critical, High, Medium, Low) with color coding:
  - Critical: Red
  - High: Orange
  - Medium: Yellow
  - Low: Green
- Title with line clamp
- Description preview
- Progress bar (logged vs estimated hours)
- Time logged indicator
- Due date with overdue highlighting
- Assignee avatar
- Hover effects with glow shadow

### TaskModal
Modal for creating/editing tasks with modern design.

**Fields:**
- Title (required)
- Description (textarea)
- Project (select)
- Assignee (select)
- Status (Backlog, To Do, In Progress, In Review, Done, Blocked)
- Priority (Critical, High, Medium, Low)
- Due Date
- Estimated Hours

**Features:**
- Backdrop blur effect
- Form validation with error messages
- Loading states with spinner
- Glass panel header and footer

### TimeLogModal
Modal for logging time to tasks.

**Features:**
- Date picker
- Hours input (0-24 with validation)
- Description textarea
- Time logs history table with:
  - Date, Hours, Description, Cost columns
  - Total hours and cost summary
- Expandable logs view
- Gradient button styling

## Usage

```tsx
import Tasks from '@/modules/tasks/Tasks';

// In router
<Route path="tasks" element={<Tasks />} />
```

## API Integration

Uses `useTasks` hook for data fetching:
- `useTasks()` - list all tasks
- `useCreateTask()` - create new task
- `useUpdateTask()` - update task
- `useLogTime()` - log time to task
- `useGetTimeLogs(taskId)` - get time logs for task

## Drag & Drop

Native HTML5 Drag & Drop API is used for moving tasks between columns:
- `draggable` attribute on TaskCard
- `onDragStart`, `onDragOver`, `onDrop` handlers on columns
- Visual feedback during drag operations

## Styling

### Custom Classes
- `.glass-panel` - Glass morphism effect
- `.neon-border` - Glowing border effect
- `.custom-scrollbar` - Styled scrollbar
- `.line-clamp-1/2/3` - Text truncation

### Animations
- Hover glow on cards: `shadow-[0_0_15px_rgba(6,107,249,0.1)]`
- Button hover: Enhanced glow effect
- Modal fade-in: `animate-in fade-in zoom-in duration-200`
- Pulse animation on In Progress indicator

## Color System

| Color | Value | Usage |
|-------|-------|-------|
| Primary | `#066bf9` | Buttons, links, active states |
| Background Dark | `#0f1723` | Main background |
| Surface Dark | `#182435` | Cards, panels |
| Surface Highlight | `#21324a` | Hover states, badges |
| Border Dark | `#2f486a` | Borders, dividers |
| Critical | `#ef4444` | Critical priority |
| High | `#f97316` | High priority |
| Medium | `#eab308` | Medium priority |
| Low | `#22c55e` | Low priority |
