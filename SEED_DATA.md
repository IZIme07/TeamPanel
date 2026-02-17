# Seed Database Script

Скрипт для инициализации тестовых данных в TeamPanel.

## Автоматический запуск

При первом запуске Docker контейнера скрипт выполняется автоматически:

```bash
docker-compose up -d
```

## Ручной запуск

### В Docker контейнере
```bash
docker-compose exec backend python seed_data.py
```

### Локально (Python)
```bash
cd backend
py seed_data.py
```

## Создаваемые данные

### Пользователи (10)
- 1 × SuperAdmin
- 3 × Admin
- 1 × Finance
- 1 × PM
- 4 × Employee

### Проекты (4)
- Website Redesign (WEB-001)
- Mobile App (MOB-001)
- API Development (API-001)
- Data Migration (DATA-001)

### Компенсации (5)
- Pending (ожидает аппрува)
- Approved 1/3
- Approved 2/3
- Approved 3/3
- Rejected

### Weekly Reports (3)
- 2 × Submitted
- 1 × Draft

### Задачи (9)
- Разные статусы: Backlog, To Do, In Progress, In Review, Done, Blocked
- Time logs для первых 5 задач

---

## Сброс данных

Для полного сброса и повторной инициализации:

```bash
# Остановить контейнеры и удалить volumes
docker-compose down -v

# Запустить заново
docker-compose up -d
```

---

## Файлы

| Файл | Описание |
|------|----------|
| `seed_data.py` | Скрипт инициализации |
| `USERS_TEST.md` | Тестовые учётные данные |

---

**Дата:** 17 февраля 2026
