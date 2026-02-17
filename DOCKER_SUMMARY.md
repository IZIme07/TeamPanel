# Docker Configuration Summary

## 📦 Созданные файлы

| Файл | Описание |
|------|----------|
| `backend/Dockerfile` | Python 3.12 + uvicorn + FastAPI |
| `backend/.dockerignore` | Исключения для Docker build |
| `frontend/Dockerfile` | Node 20 build + nginx alpine |
| `frontend/nginx.conf` | nginx config с proxy на backend |
| `frontend/.dockerignore` | Исключения для Docker build |
| `docker-compose.yml` | Development (SQLite, port 18274) |
| `docker-compose.prod.yml` | Production (PostgreSQL) |
| `.env.docker` | Шаблон переменных окружения |
| `DOCKER.md` | Полная документация по Docker |

---

## 🌐 Порты

### Внешние (уникальные, неочевидные)

| Порт | Сервис | Описание |
|------|--------|----------|
| **18274** | Frontend | Web интерфейс (вместо стандартных 80/3000/8080) |

### Внутренние (не экспортируются наружу)

| Порт | Сервис | Описание |
|------|--------|----------|
| 8000 | Backend | FastAPI API |
| 5432 | PostgreSQL | База данных (production) |
| 80 | nginx | Frontend внутри контейнера |

---

## 🔐 Переменные окружения (.env)

```bash
# Security - CHANGE IN PRODUCTION!
SECRET_KEY=tp-s3cr3t-k3y-2026-ch4ng3-m3-1n-pr0d

# Database password (production only)
DB_PASSWORD=tp-db-p4ssw0rd-2026

# External access port
EXTERNAL_PORT=18274
```

---

## 🚀 Команды запуска

### Development
```bash
docker-compose up -d
```

### Production
```bash
cp .env.docker .env
# Отредактировать .env с надёжными паролями
docker-compose -f docker-compose.prod.yml up -d
```

### Проверка
```bash
# Статус
docker-compose ps

# Логи
docker-compose logs -f backend
docker-compose logs -f frontend

# Остановка
docker-compose down
```

---

## 🏗️ Architecture

```
                    ┌─────────────────────┐
                    │   User Browser      │
                    │  localhost:18274    │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │   Frontend (nginx)  │
                    │   Port: 80          │
                    │   (mapped to 18274) │
                    └──────────┬──────────┘
                               │ /api/*
                               ▼
                    ┌─────────────────────┐
                    │   Backend (FastAPI) │
                    │   Port: 8000        │
                    │   (internal only)   │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ PostgreSQL / SQLite │
                    │   Port: 5432        │
                    │   (internal only)   │
                    └─────────────────────┘
```

---

## 📊 Docker Images

| Image | Size | Описание |
|-------|------|----------|
| `teampanel-backend` | ~150MB | Python 3.12 slim + dependencies |
| `teampanel-frontend` | ~50MB | nginx alpine + static assets |

---

## 🔒 Security Features

1. **Non-root user** в контейнерах
2. **Health checks** для всех сервисов
3. **Private network** (172.28.0.0/16)
4. **Internal ports** не экспортируются
5. **Environment variables** через .env файл

---

## 💾 Volumes

| Volume | Сервис | Описание |
|--------|--------|----------|
| `backend-data` | backend | SQLite database |
| `postgres-data` | database | PostgreSQL data (prod) |
| `backend-logs` | backend | Application logs (prod) |

---

## 🛠️ Troubleshooting

### Сброс и пересоздание
```bash
docker-compose down -v  # Удалить volumes
docker-compose up -d --build  # Пересобрать и запустить
```

### Проверка логов
```bash
docker-compose logs backend
docker-compose logs frontend
```

### Доступ в контейнер
```bash
docker-compose exec backend bash
docker-compose exec frontend sh
```

---

**Дата:** 17 февраля 2026  
**Статус:** ✅ Готово к развёртыванию
