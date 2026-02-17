# TeamPanel - Инструкция по Запуску

## 🚀 Быстрый старт

### Шаг 1: Проверка требований

```bash
# Проверка Docker
docker --version
docker-compose --version
```

### Шаг 2: Запуск

```bash
# Перейдите в директорию проекта
cd C:\Users\rrr\Documents\TeamPanel

# Запустите контейнеры
docker-compose up -d --build

# Дождитесь запуска (2-5 минут)
docker-compose ps
```

**Ожидаемый результат:**
```
NAME                 STATUS         PORTS
teampanel-web-svc    Up (healthy)   0.0.0.0:18274->80/tcp
teampanel-api-svc    Up (healthy)   8000/tcp
```

### Шаг 3: Проверка

Откройте в браузере: **http://localhost:18274**

### Шаг 4: Вход в систему

Используйте учётные данные SuperAdmin:

- **Email:** `admin@teampanel.local`
- **Password:** `admin123`

---

## 📋 Тестовые Данные

После первого запуска автоматически создаются:

### Пользователи
- 1 × SuperAdmin
- 3 × Admin (approvers)
- 1 × Finance
- 1 × PM
- 4 × Employee

### Проекты
- Website Redesign (WEB-001)
- Mobile App (MOB-001)
- API Development (API-001)
- Data Migration (DATA-001)

### Компенсации
- Pending ($150)
- Approved 1/3 ($299.99)
- Approved 2/3 ($89.50)
- Approved 3/3 ($499.00)
- Rejected ($1500.00)

### Задачи
- 9 задач с разными статусами
- Time logs для первых 5 задач

### Weekly Reports
- 3 отчёта за текущую неделю

---

## 🔧 Управление

### Просмотр логов
```bash
# Все логи
docker-compose logs -f

# Только backend
docker-compose logs -f backend

# Только frontend
docker-compose logs -f frontend
```

### Остановка
```bash
docker-compose down
```

### Сброс данных
```bash
# Остановить и удалить volumes
docker-compose down -v

# Запустить заново
docker-compose up -d --build
```

### Повторная инициализация данных
```bash
# Выполнить seed скрипт
docker-compose exec backend python seed_data.py
```

---

## 🏥 Troubleshooting

### Контейнер не запускается

```bash
# Проверка статуса
docker-compose ps

# Проверка логов
docker-compose logs backend
docker-compose logs frontend

# Пересоздать контейнеры
docker-compose down
docker-compose up -d --build --force-recreate
```

### Ошибка "Address already in use"

Порт 18274 занят другим приложением:

```bash
# Найти процесс на порту
netstat -ano | findstr :18274

# Убить процесс
taskkill /PID <PID> /F
```

Или измените порт в `.env`:
```
EXTERNAL_PORT=18275
```

### Frontend не подключается к backend

Проверьте CORS в `.env`:
```
CORS_ORIGINS=["http://localhost:18274"]
```

### Ошибка базы данных

```bash
# Сбросить базу
docker-compose down -v
docker-compose up -d
```

---

## 📖 Документация

| Файл | Описание |
|------|----------|
| [README.md](README.md) | Quick Start |
| [DOCKER.md](DOCKER.md) | Docker документация |
| [USERS_TEST.md](USERS_TEST.md) | Пользователи |
| [SEED_DATA.md](SEED_DATA.md) | Seed данные |
| [FINAL_SUMMARY.md](FINAL_SUMMARY.md) | Итоговая сводка |

---

## 🌐 Порты

| Сервис | Порт | Описание |
|--------|------|----------|
| Frontend | 18274 | Web интерфейс |
| Backend | 8000 | API (внутри сети) |

---

## 👥 Пользователи для входа

| Роль | Email | Password |
|------|-------|----------|
| SuperAdmin | admin@teampanel.local | admin123 |
| Admin 1 | admin1@teampanel.local | admin123 |
| Admin 2 | admin2@teampanel.local | admin123 |
| Admin 3 | admin3@teampanel.local | admin123 |
| Finance | finance@teampanel.local | finance123 |
| PM | pm@teampanel.local | pm123 |
| Employee 1 | employee1@teampanel.local | emp123 |
| Employee 2 | employee2@teampanel.local | emp123 |
| Employee 3 | employee3@teampanel.local | emp123 |
| Employee 4 | employee4@teampanel.local | emp123 |

---

**Дата:** 17 февраля 2026  
**Версия:** 0.1.0
