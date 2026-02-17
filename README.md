# TeamPanel - Quick Start Guide

## 🚀 Запуск через Docker (рекомендуется)

### 1. Запуск
```bash
# Запуск контейнеров
docker-compose up -d

# Проверка статуса
docker-compose ps

# Просмотр логов
docker-compose logs -f
```

**Доступ:** http://localhost:18274

### 2. Тестовые пользователи

После первого запуска создаются тестовые пользователи:

| Роль | Email | Password |
|------|-------|----------|
| **SuperAdmin** | `admin@teampanel.local` | `admin123` |
| Admin | `admin1@teampanel.local` | `admin123` |
| Finance | `finance@teampanel.local` | `finance123` |
| PM | `pm@teampanel.local` | `pm123` |
| Employee | `employee1@teampanel.local` | `emp123` |

📖 **Полный список:** [USERS_TEST.md](USERS_TEST.md)

### 3. Остановка
```bash
docker-compose down
```

### 4. Сброс данных
```bash
docker-compose down -v  # Удалить volumes
docker-compose up -d    # Запустить заново
```

📖 **Подробная документация:** [DOCKER.md](DOCKER.md) | [SEED_DATA.md](SEED_DATA.md)

---

## Локальная разработка

### Backend

```bash
cd backend

# Создать виртуальное окружение
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Установить зависимости
pip install -r requirements.txt

# Создать .env файл
cp .env.example .env

# Запустить сервер
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Backend доступен:** http://localhost:8000  
**API документация:** http://localhost:8000/docs

### Frontend

```bash
cd frontend

# Установить зависимости
npm install

# Создать .env файл
cp .env.example .env

# Запустить dev сервер
npm run dev
```

**Frontend доступен:** http://localhost:5173

---

## Default Credentials

При первом запуске создаётся SuperAdmin:

| Поле | Значение |
|------|----------|
| Email | `admin@teampanel.local` |
| Password | `admin123` |

---

## Роли в системе

| Роль | Описание |
|------|----------|
| **Employee** | Свои компенсации, отчёты, задачи |
| **Admin** | Все компенсации/отчёты, approve chain |
| **Finance** | Зарплаты, стоимость проектов, mark paid |
| **PM** | Проекты, задачи, отчёты в scope |
| **SuperAdmin** | Полный доступ ко всему |

---

## API Endpoints

### Auth
- `POST /api/auth/login` - Login (OAuth2 form-data)
- `POST /api/auth/login/json` - Login (JSON body)
- `POST /api/auth/refresh` - Refresh token
- `GET /api/auth/me` - Current user
- `GET /api/auth/me/full` - Full user info with projects

### Compensations
- `GET /api/compensations` - List with filters
- `POST /api/compensations` - Create (draft/submit)
- `GET /api/compensations/{id}` - Details
- `PATCH /api/compensations/{id}` - Update (before 1st approve)
- `DELETE /api/compensations/{id}` - Cancel
- `POST /api/compensations/{id}/approve` - Approve step
- `POST /api/compensations/{id}/reject` - Reject
- `POST /api/compensations/{id}/mark-paid` - Mark paid (Finance)
- `GET /api/compensations/{id}/audit` - Audit log

### Reports
- `GET /api/reports/weekly?week=YYYY-WNN` - List reports
- `POST /api/reports/weekly` - Create weekly report
- `POST /api/reports/weekly/{id}/submit` - Submit report
- `PATCH /api/reports/weekly/{id}` - Update draft
- `GET /api/reports/analytics` - Analytics (hours/costs)
- `GET /api/reports/export?format=csv` - Export CSV/XLSX

### Tasks
- `GET /api/tasks` - List with filters
- `POST /api/tasks` - Create task
- `GET /api/tasks/{id}` - Task details
- `PATCH /api/tasks/{id}` - Update task
- `DELETE /api/tasks/{id}` - Delete task
- `POST /api/tasks/{id}/assign` - Assign employee
- `POST /api/tasks/{id}/status` - Change status
- `GET /api/tasks/analytics/summary` - Task analytics

### Time Logs
- `GET /api/timelogs` - List with filters
- `POST /api/timelogs` - Log time
- `DELETE /api/timelogs/{id}` - Delete timelog
- `GET /api/timelogs/week?week=YYYY-WNN` - Week logs (pre-fill)

---

## Database Models

### Users & Roles
- `users` - Пользователи
- `roles` - Роли (Employee, Admin, Finance, PM, SuperAdmin)
- `user_role` - Связь пользователей и ролей
- `user_project_access` - Доступ к проектам

### Projects
- `projects` - Проекты
- `project_members` - Участники проектов

### Compensations
- `compensations` - Заявки на компенсацию
- `compensation_files` - Файлы (чеки/инвойсы)
- `compensation_approvals` - 3-step approval chain
- `compensation_audit` - Audit log

### Reports
- `weekly_reports` - Недельные отчёты
- `weekly_report_lines` - Строки по проектам
- `weekly_report_entries` - Дневные записи часов

### Salaries
- `salaries` - Зарплаты сотрудников (Finance only)
- `settings` - Настройки системы

### Tasks
- `tasks` - Задачи
- `time_logs` - Логи времени

---

## Compensation Status Flow

```
Draft → Submitted → Approval_1 → Approval_2 → Approval_3 → Approved → Paid
                         ↓            ↓            ↓
                      Rejected    Rejected    Rejected
```

**Требования:**
- 3 аппрува от разных админов
- Один админ не может закрыть 2 шага
- Редактирование только до 1-го аппрува
- При 3/3 статус автоматически "Approved"

---

## Weekly Report Structure

**7 дней:** Пн, Вт, Ср, Чт, Пт, Сб, Вс

**Валидации:**
- Проект обязателен в каждой строке
- Нельзя один проект дважды
- Часы int >= 0
- День лимит: 12 часов (настраиваемый)
- Неделя лимит: 48 часов (настраиваемый)
- Дедлайн: понедельник 12:00 после окончания недели

**Формула расчёта стоимости:**
```
hour_rate = salary_month / days_in_month / 8
project_cost = Σ (hour_rate × hours_on_project)
```

---

## Task Statuses

- **Backlog** - В бэклоге
- **To Do** - Готово к работе
- **In Progress** - В работе
- **In Review** - На проверке
- **Done** - Готово
- **Blocked** - Заблокировано

---

## Environment Variables

### Backend (.env)
```env
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
DATABASE_URL=sqlite:///./teampanel.db
ENVIRONMENT=development
```

### Frontend (.env)
```env
VITE_API_URL=http://localhost:8000/api
```

---

## Project Structure

```
TeamPanel/
├── backend/
│   ├── app/
│   │   ├── api/           # API endpoints
│   │   │   ├── auth.py
│   │   │   ├── compensations.py
│   │   │   ├── reports.py
│   │   │   ├── tasks.py
│   │   │   └── timelogs.py
│   │   ├── core/          # Config, security
│   │   │   ├── config.py
│   │   │   └── security.py
│   │   ├── db/            # Database
│   │   │   ├── base.py
│   │   │   └── session.py
│   │   ├── models/        # SQLAlchemy models
│   │   │   ├── user.py
│   │   │   ├── project.py
│   │   │   ├── compensation.py
│   │   │   ├── report.py
│   │   │   ├── salary.py
│   │   │   └── task.py
│   │   ├── schemas/       # Pydantic schemas
│   │   │   ├── auth.py
│   │   │   ├── rbac.py
│   │   │   ├── compensation.py
│   │   │   ├── report.py
│   │   │   └── task.py
│   │   ├── services/      # Business logic
│   │   │   ├── rbac.py
│   │   │   ├── audit.py
│   │   │   ├── user.py
│   │   │   ├── compensation.py
│   │   │   ├── report.py
│   │   │   └── task.py
│   │   └── main.py
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ui/
│   │   │   └── layout/
│   │   ├── modules/
│   │   │   ├── compensations/
│   │   │   ├── reports/
│   │   │   └── tasks/
│   │   ├── hooks/
│   │   ├── services/
│   │   └── styles/
│   ├── package.json
│   └── vite.config.ts
├── ARCHITECTURE.md
├── OVERVIEW.md
└── README.md
```

---

## Testing

### Backend
```bash
cd backend
pytest  # TODO: добавить тесты
```

### Frontend
```bash
cd frontend
npm test  # TODO: добавить тесты
```

---

## Next Steps (MVP-2)

- [ ] Smart features: pre-fill weekly report из timelogs
- [ ] Аномалии: 12 часов в день, 0 часов за неделю, скачки
- [ ] Умные напоминания: Пт 16:00, Вс 18:00, Пн 10:00
- [ ] Estimate vs actual для задач
- [ ] Email/Slack уведомления
- [ ] PostgreSQL для production
- [ ] Docker контейнеризация
