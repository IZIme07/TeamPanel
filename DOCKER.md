# TeamPanel Docker Deployment Guide

## Быстрый старт

### Development (SQLite)
```bash
# Запуск development версии
docker-compose up -d

# Проверка статуса
docker-compose ps

# Просмотр логов
docker-compose logs -f

# Остановка
docker-compose down
```

**Доступ:** http://localhost:18274

### Production (PostgreSQL)
```bash
# 1. Создать .env файл
cp .env.docker .env

# 2. Сгенерировать SECRET_KEY
python -c "import secrets; print(secrets.token_urlsafe(32))"

# 3. Отредактировать .env с вашими значениями:
# SECRET_KEY=<сгенерированный ключ>
# DB_PASSWORD=<надёжный пароль>
# EXTERNAL_PORT=18274

# 4. Запуск production версии
docker-compose -f docker-compose.prod.yml up -d

# 5. Проверка
docker-compose -f docker-compose.prod.yml ps
```

**Доступ:** http://localhost:18274 (или ваш порт из .env)

---

## Порты

| Сервис | Внутренний | Внешний | Описание |
|--------|------------|---------|----------|
| Frontend | 80 | 18274 | Web интерфейс |
| Backend | 8000 | - | API (только внутри сети) |
| PostgreSQL | 5432 | - | БД (только внутри сети) |

---

## Переменные окружения

| Переменная | Описание | Пример |
|------------|----------|--------|
| `SECRET_KEY` | Ключ для JWT токенов | `tp-s3cr3t-...` |
| `DB_PASSWORD` | Пароль PostgreSQL | `tp-db-p4ssw0rd-...` |
| `EXTERNAL_PORT` | Порт для доступа к приложению | `18274` |

---

## Команды управления

```bash
# Запуск
docker-compose up -d

# Остановка
docker-compose down

# Перезапуск
docker-compose restart

# Просмотр логов
docker-compose logs -f [service_name]

# Выполнение команды в контейнере
docker-compose exec backend python -c "from app.db.base import Base; from app.db.session import engine; Base.metadata.create_all(bind=engine)"

# Очистка (данные будут удалены!)
docker-compose down -v
```

---

## Backup базы данных

### SQLite (development)
```bash
docker-compose exec backend cp /app/data/teampanel.db /tmp/backup.db
docker-compose cp backend:/tmp/backup.db ./backup-$(date +%Y%m%d).db
```

### PostgreSQL (production)
```bash
# Backup
docker-compose -f docker-compose.prod.yml exec database pg_dump -U teampanel teampanel > backup-$(date +%Y%m%d).sql

# Restore
docker-compose -f docker-compose.prod.yml exec -T database psql -U teampanel teampanel < backup-20260217.sql
```

---

## Обновление

```bash
# Pull новых образов
docker-compose pull

# Пересоздание контейнеров
docker-compose up -d --force-recreate

# Cleanup старых образов
docker image prune -f
```

---

## Troubleshooting

### Контейнер не запускается
```bash
# Проверка логов
docker-compose logs backend
docker-compose logs frontend

# Проверка здоровья
docker-compose ps
```

### Ошибки CORS
Убедитесь что `CORS_ORIGINS` в .env соответствует вашему порту:
```
CORS_ORIGINS=["http://localhost:18274"]
```

### Проблемы с базой данных
```bash
# Проверка подключения к БД
docker-compose exec backend python -c "from app.db.session import engine; print(engine.connect())"
```

---

## Безопасность

1. **Смените SECRET_KEY** в production
2. **Используйте надёжный пароль** для БД
3. **Не коммитьте .env файл** в git
4. **Используйте HTTPS** в production (nginx reverse proxy)
5. **Регулярно обновляйте** образы

---

## Architecture

```
┌─────────────────┐
│   User Browser  │
│  localhost:18274│
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌──────────────────┐
│    Frontend     │────▶│     Backend      │
│   nginx:80      │     │   uvicorn:8000   │
│  (port 18274)   │     │                  │
└─────────────────┘     └─────────┬────────┘
                                  │
                                  ▼
                         ┌──────────────────┐
                         │   PostgreSQL     │
                         │   :5432          │
                         └──────────────────┘
```
