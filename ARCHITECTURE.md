# TeamPanel Architecture

## Stack
- **Backend**: Python 3.11+ / FastAPI / SQLAlchemy / Pydantic / Alembic
- **Frontend**: React 18 / TypeScript / Bootstrap 5 / React Query
- **Database**: SQLite (MVP) / PostgreSQL (production)
- **Auth**: JWT (HS256)

## Project Structure
```
TeamPanel/
├── backend/
│   ├── app/
│   │   ├── api/              # API endpoints
│   │   ├── core/             # Config, security, JWT
│   │   ├── db/               # Database, session, base
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic
│   │   └── main.py           # FastAPI app
│   ├── alembic/              # DB migrations
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable UI components
│   │   ├── modules/          # Feature modules (Compensations, Reports, Tasks)
│   │   ├── hooks/            # Custom React hooks
│   │   ├── services/         # API client
│   │   ├── store/            # State management
│   │   └── App.tsx
│   ├── package.json
│   └── vite.config.ts
└── OVERVIEW.md
```

## Modules (MVP-1)
1. **RBAC** — Users, Roles, Scopes, JWT Auth
2. **Compensations** — 3-step approval chain, statuses, audit
3. **Weekly Reports** — Time tracking, validation, analytics
4. **Analytics** — Project cost calculation, exports

## Modules (MVP-2)
5. **Tasks** — Task management, statuses, time logs
6. **Smart Features** — Pre-fill, anomalies, reminders

## Database Models

### Users & Roles
- `users` — id, name, email, team_id, is_active
- `roles` — id, name (Employee, Admin, Finance, PM, SuperAdmin)
- `user_roles` — user_id, role_id
- `user_project_access` — user_id, project_id, access_level

### Projects
- `projects` — id, name, code, currency, is_active
- `project_members` — project_id, user_id, role_in_project

### Compensations
- `compensations` — id, user_id, project_id, category_id, amount, currency, expense_date, description, status
- `compensation_files` — id, compensation_id, file_url, file_name
- `compensation_approvals` — id, compensation_id, step_number (1-3), approver_user_id, status, comment, acted_at
- `compensation_audit` — id, compensation_id, actor_id, action, payload_json, created_at

### Reports
- `weekly_reports` — id, user_id, week_start_date, status
- `weekly_report_lines` — id, report_id, project_id
- `weekly_report_entries` — id, line_id, date, hours

### Salaries (Finance only)
- `salaries` — user_id, salary_month, currency, effective_from, effective_to

### Tasks (MVP-2)
- `tasks` — id, project_id, title, description, status, priority, estimate_hours, assignee_id, due_date
- `time_logs` — id, user_id, task_id, project_id, date, hours, comment

## API Endpoints

### Auth
- `POST /api/auth/login` — JWT token
- `POST /api/auth/refresh` — Refresh token
- `GET /api/auth/me` — Current user info

### Compensations
- `GET /api/compensations` — List with filters
- `POST /api/compensations` — Create draft/submit
- `GET /api/compensations/{id}` — Get details
- `PATCH /api/compensations/{id}` — Edit (before 1st approve)
- `POST /api/compensations/{id}/approve` — Approve step
- `POST /api/compensations/{id}/reject` — Reject with reason
- `POST /api/compensations/{id}/mark-paid` — Mark as paid

### Reports
- `GET /api/reports/weekly?week=YYYY-WNN` — Get weekly report
- `POST /api/reports/weekly` — Create/save report
- `POST /api/reports/weekly/{id}/submit` — Submit report
- `GET /api/reports/analytics` — Analytics with filters
- `GET /api/reports/export` — CSV/XLSX export

### Tasks (MVP-2)
- `GET/POST/PATCH/DELETE /api/tasks` — CRUD
- `POST /api/time-logs` — Log time
- `GET /api/time-logs` — Get time logs

### Admin
- `GET /api/admin/users` — User management
- `GET /api/admin/projects` — Project management
- `GET /api/admin/audit` — Audit log

## Security
- JWT authentication with refresh tokens
- RBAC middleware for all endpoints
- Scope-based filtering (projects, teams)
- Audit logging for all mutations

## Rate Calculation
```
hour_rate = salary_month / days_in_month / 8
project_cost = Σ (hour_rate × hours_on_project)
```
Configurable: `rate_mode = calendar_days | work_days`
