# SLA Analytics Service

Сервис для мониторинга SLA (Service Level Agreement) по обращениям/заявкам с автоматическими уведомлениями при росте нарушений.

## Возможности

- **Расчёт SLA-нарушений** по заданным правилам (время реакции и время решения)
- **Настраиваемый порог уведомлений** (например, >10% нарушений за день)
- **Ежедневные отчёты** с разбивкой по приоритетам
- **Уведомления** через email и webhook

## Быстрый старт

### 1. Установка зависимостей

```bash
# Создание виртуального окружения
python -m venv venv

# Активация (Windows)
venv\Scripts\activate

# Активация (Linux/Mac)
source venv/bin/activate

# Установка зависимостей
pip install -r requirements.txt
```

### 2. Настройка окружения

```bash
# Копирование примера конфигурации
copy .env.example .env  # Windows
cp .env.example .env    # Linux/Mac
```

Отредактируйте `.env` при необходимости:

```env
# База данных (по умолчанию SQLite)
DATABASE_URL=sqlite+aiosqlite:///./sla_analytics.db

# Webhook для уведомлений (можно использовать https://webhook.site)
WEBHOOK_URL=https://webhook.site/your-unique-url

# Порог нарушений (%)
NOTIFICATION_THRESHOLD_PERCENT=10.0

# Время ежедневного отчёта (по умолчанию 09:00)
DAILY_REPORT_HOUR=9
DAILY_REPORT_MINUTE=0
```

### 3. Заполнение тестовыми данными

```bash
python scripts/seed_data.py
```

Скрипт создаст:
- 4 правила SLA для разных приоритетов
- 60+ тикетов за последние 7 дней
- Конфигурацию уведомлений
- Рассчитает SLA-нарушения

### 4. Запуск сервиса

```bash
uvicorn app.main:app --reload
```

Сервис будет доступен по адресу: http://localhost:8000

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Endpoints

### Тикеты

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/api/tickets` | Список тикетов с фильтрацией |
| POST | `/api/tickets` | Создание тикета |
| GET | `/api/tickets/{id}` | Получение тикета |
| PUT | `/api/tickets/{id}` | Обновление тикета |
| DELETE | `/api/tickets/{id}` | Удаление тикета |

### Правила SLA

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/api/sla-rules` | Список всех правил |
| POST | `/api/sla-rules` | Создание правила |
| GET | `/api/sla-rules/{priority}` | Получение правила по приоритету |
| PUT | `/api/sla-rules/{priority}` | Обновление правила |

### Отчёты

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/api/reports/daily` | Отчёт за день |
| GET | `/api/reports/range` | Отчёты за период |
| POST | `/api/reports/generate` | Принудительная генерация |

### Настройки уведомлений

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/api/settings/notifications` | Текущие настройки |
| POST | `/api/settings/notifications` | Создание настроек |
| PUT | `/api/settings/notifications` | Обновление настроек |
| POST | `/api/settings/notifications/test` | Тестовая отправка |

## Правила SLA по умолчанию

| Приоритет | Время реакции | Время решения |
|-----------|---------------|---------------|
| critical | 1 час | 4 часа |
| high | 4 часа | 24 часа |
| medium | 8 часов | 72 часа |
| low | 24 часа | 168 часов (7 дней) |

## Примеры использования

### Получение отчёта за вчера

```bash
curl http://localhost:8000/api/reports/daily
```

### Получение отчёта за конкретную дату

```bash
curl "http://localhost:8000/api/reports/daily?report_date=2025-01-28"
```

### Тестовая отправка уведомления

```bash
curl -X POST "http://localhost:8000/api/settings/notifications/test" \
  -H "Content-Type: application/json" \
  -d '{"webhook_url": "https://webhook.site/your-url"}'
```

### Создание тикета

```bash
curl -X POST "http://localhost:8000/api/tickets" \
  -H "Content-Type: application/json" \
  -d '{
    "external_id": "TICKET-99999",
    "title": "Тестовый тикет",
    "priority": "high",
    "category": "Тест"
  }'
```

### Обновление правила SLA

```bash
curl -X PUT "http://localhost:8000/api/sla-rules/critical" \
  -H "Content-Type: application/json" \
  -d '{
    "response_time_hours": 0.5,
    "resolution_time_hours": 2
  }'
```

## Структура проекта

```
service-analytics-for-sber/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI приложение
│   ├── config.py            # Настройки из env
│   ├── database.py          # Подключение к БД
│   ├── scheduler.py         # Ежедневные задачи
│   ├── models/              # SQLAlchemy модели
│   │   ├── ticket.py
│   │   ├── sla_rule.py
│   │   ├── violation.py
│   │   └── notification.py
│   ├── schemas/             # Pydantic схемы
│   │   ├── ticket.py
│   │   ├── sla_rule.py
│   │   ├── violation.py
│   │   ├── notification.py
│   │   └── report.py
│   ├── services/            # Бизнес-логика
│   │   ├── sla_calculator.py
│   │   ├── report_generator.py
│   │   └── notifier.py
│   └── api/                 # REST endpoints
│       ├── tickets.py
│       ├── sla_rules.py
│       ├── reports.py
│       └── settings.py
├── scripts/
│   └── seed_data.py         # Тестовые данные
├── tests/
├── requirements.txt
├── .env.example
└── README.md
```

## Формат уведомлений

### Webhook (JSON)

```json
{
  "event": "sla_daily_report",
  "timestamp": "2025-01-29T09:00:00",
  "report": {
    "date": "2025-01-28",
    "total_tickets": 15,
    "total_violations": 3,
    "response_violations": 2,
    "resolution_violations": 1,
    "violation_rate": 20.0,
    "threshold_percent": 10.0,
    "threshold_exceeded": true,
    "summary": "Отчёт за 28.01.2025: ...",
    "by_priority": [
      {
        "priority": "critical",
        "total_tickets": 2,
        "total_violations": 1,
        "violation_rate": 50.0
      }
    ]
  }
}
```

### Email

Отправляется HTML-письмо с таблицей статистики по приоритетам и визуальным индикатором превышения порога.

## Автоматические задачи

Сервис использует APScheduler для выполнения ежедневных задач:

1. **Расчёт SLA-нарушений** за прошедший день
2. **Генерация отчёта** с разбивкой по приоритетам
3. **Отправка уведомлений** при превышении порога

По умолчанию задача выполняется в 09:00 (настраивается через `DAILY_REPORT_HOUR` и `DAILY_REPORT_MINUTE`).

## Тестирование Webhook

Для тестирования webhook-уведомлений рекомендуется использовать:

1. **webhook.site** - https://webhook.site (бесплатный онлайн-сервис)
2. **requestbin.com** - https://requestbin.com
3. Локальный сервер на Python:

```python
# simple_webhook_server.py
from http.server import HTTPServer, BaseHTTPRequestHandler
import json

class WebhookHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        body = self.rfile.read(content_length)
        print(json.dumps(json.loads(body), indent=2, ensure_ascii=False))
        self.send_response(200)
        self.end_headers()

HTTPServer(('localhost', 9000), WebhookHandler).serve_forever()
```

## Тест-кейсы для проверки требований

Данный раздел содержит тест-кейсы для проверки соответствия сервиса изначальным критериям готовности.

### Требование 1: Расчёт SLA-нарушений по правилам (реакция/решение)

#### TC-1.1: Проверка нарушения SLA по времени реакции

**Предусловия:** Сервис запущен, правила SLA настроены (critical: 1 час реакции)

**Шаги:**
```powershell
# 1. Создать тикет с приоритетом critical
Invoke-RestMethod -Uri "http://localhost:8000/api/tickets" -Method Post -ContentType "application/json" -Body '{
  "external_id": "TC-1-1-001",
  "title": "Тест нарушения SLA реакции",
  "priority": "critical",
  "created_at": "2026-01-29T10:00:00"
}'

# 2. Обновить тикет - время реакции превышает 1 час (нарушение)
Invoke-RestMethod -Uri "http://localhost:8000/api/tickets/1" -Method Put -ContentType "application/json" -Body '{
  "first_response_at": "2026-01-29T12:30:00"
}'

# 3. Запустить генерацию отчёта с пересчётом нарушений
Invoke-RestMethod -Uri "http://localhost:8000/api/reports/generate?report_date=2026-01-29&recalculate=true" -Method Post
```

**Ожидаемый результат:** В отчёте `response_violations` > 0, тикет отмечен как нарушивший SLA по времени реакции.

---

#### TC-1.2: Проверка нарушения SLA по времени решения

**Предусловия:** Сервис запущен, правила SLA настроены (high: 24 часа решения)

**Шаги:**
```powershell
# 1. Создать тикет с приоритетом high
Invoke-RestMethod -Uri "http://localhost:8000/api/tickets" -Method Post -ContentType "application/json" -Body '{
  "external_id": "TC-1-2-001",
  "title": "Тест нарушения SLA решения",
  "priority": "high",
  "created_at": "2026-01-28T10:00:00",
  "first_response_at": "2026-01-28T11:00:00"
}'

# 2. Обновить тикет - время решения превышает 24 часа (нарушение)
Invoke-RestMethod -Uri "http://localhost:8000/api/tickets/2" -Method Put -ContentType "application/json" -Body '{
  "status": "resolved",
  "resolved_at": "2026-01-30T12:00:00"
}'

# 3. Запустить генерацию отчёта
Invoke-RestMethod -Uri "http://localhost:8000/api/reports/generate?report_date=2026-01-28&recalculate=true" -Method Post
```

**Ожидаемый результат:** В отчёте `resolution_violations` > 0.

---

#### TC-1.3: Проверка соблюдения SLA (без нарушений)

**Шаги:**
```powershell
# 1. Создать тикет с приоритетом medium (8 часов реакции, 72 часа решения)
Invoke-RestMethod -Uri "http://localhost:8000/api/tickets" -Method Post -ContentType "application/json" -Body '{
  "external_id": "TC-1-3-001",
  "title": "Тикет без нарушений",
  "priority": "medium",
  "created_at": "2026-01-29T10:00:00",
  "first_response_at": "2026-01-29T12:00:00",
  "resolved_at": "2026-01-29T20:00:00",
  "status": "resolved"
}'
```

**Ожидаемый результат:** Тикет не попадает в список нарушений (реакция за 2 часа < 8 часов, решение за 10 часов < 72 часов).

---

### Требование 2: Настраиваемый порог уведомлений

#### TC-2.1: Проверка настройки порога уведомлений

**Шаги:**
```powershell
# 1. Получить текущие настройки
Invoke-RestMethod -Uri "http://localhost:8000/api/settings/notifications" -Method Get

# 2. Изменить порог на 5%
Invoke-RestMethod -Uri "http://localhost:8000/api/settings/notifications" -Method Put -ContentType "application/json" -Body '{
  "threshold_percent": 5.0
}'

# 3. Проверить, что порог изменился
Invoke-RestMethod -Uri "http://localhost:8000/api/settings/notifications" -Method Get
```

**Ожидаемый результат:** `threshold_percent` = 5.0 в ответе.

---

#### TC-2.2: Проверка срабатывания порога

**Шаги:**
```powershell
# 1. Установить порог 10%
Invoke-RestMethod -Uri "http://localhost:8000/api/settings/notifications" -Method Put -ContentType "application/json" -Body '{
  "threshold_percent": 10.0
}'

# 2. Получить отчёт (при >10% нарушений threshold_exceeded = true)
Invoke-RestMethod -Uri "http://localhost:8000/api/reports/daily" -Method Get
```

**Ожидаемый результат:** Если `violation_rate` > 10, то `threshold_exceeded` = true.

---

### Требование 3: Ежедневный отчёт с разбивкой по приоритетам

#### TC-3.1: Проверка структуры ежедневного отчёта

**Шаги:**
```powershell
# Получить отчёт за вчера
$report = Invoke-RestMethod -Uri "http://localhost:8000/api/reports/daily" -Method Get
$report | ConvertTo-Json -Depth 10
```

**Ожидаемый результат:** Отчёт содержит:
- `report_date` - дата отчёта
- `total_tickets` - общее количество тикетов
- `total_violations` - общее количество нарушений
- `response_violations` - нарушения по времени реакции
- `resolution_violations` - нарушения по времени решения
- `violation_rate` - процент нарушений
- `threshold_exceeded` - флаг превышения порога
- `by_priority` - массив со статистикой по каждому приоритету

---

#### TC-3.2: Проверка разбивки по приоритетам

**Шаги:**
```powershell
$report = Invoke-RestMethod -Uri "http://localhost:8000/api/reports/daily" -Method Get
$report.by_priority | Format-Table priority, total_tickets, total_violations, violation_rate
```

**Ожидаемый результат:** Таблица содержит 4 строки (critical, high, medium, low) с индивидуальной статистикой для каждого приоритета.

---

#### TC-3.3: Проверка отчёта за указанную дату

**Шаги:**
```powershell
# Отчёт за конкретную дату
Invoke-RestMethod -Uri "http://localhost:8000/api/reports/daily?report_date=2026-01-27" -Method Get
```

**Ожидаемый результат:** `report_date` = "2026-01-27".

---

#### TC-3.4: Проверка отчёта за период

**Шаги:**
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/reports/range?date_from=2026-01-25&date_to=2026-01-28" -Method Get
```

**Ожидаемый результат:** Массив `reports` содержит 4 отчёта (по одному на каждый день), `total_days` = 4.

---

### Требование 4: Механизм отправки уведомлений (email/webhook)

#### TC-4.1: Тестовая отправка webhook

**Предусловия:** Получить уникальный URL на https://webhook.site

**Шаги:**
```powershell
# 1. Отправить тестовое уведомление на webhook.site
Invoke-RestMethod -Uri "http://localhost:8000/api/settings/notifications/test" -Method Post -ContentType "application/json" -Body '{
  "webhook_url": "https://webhook.site/YOUR-UNIQUE-URL"
}'
```

**Ожидаемый результат:** 
- API возвращает `success: true` для webhook
- На webhook.site виден входящий POST-запрос с JSON-телом отчёта

---

#### TC-4.2: Настройка webhook в конфигурации

**Шаги:**
```powershell
# 1. Настроить webhook URL
Invoke-RestMethod -Uri "http://localhost:8000/api/settings/notifications" -Method Put -ContentType "application/json" -Body '{
  "webhook_url": "https://webhook.site/YOUR-UNIQUE-URL",
  "webhook_enabled": true,
  "threshold_percent": 5.0
}'

# 2. Сгенерировать отчёт принудительно (если процент нарушений > 5%, отправится уведомление)
Invoke-RestMethod -Uri "http://localhost:8000/api/reports/generate?recalculate=true" -Method Post
```

**Ожидаемый результат:** При `threshold_exceeded: true` уведомление отправляется на webhook.

---

#### TC-4.3: Проверка структуры webhook payload

**Ожидаемая структура JSON на webhook:**
```json
{
  "event": "sla_daily_report",
  "timestamp": "2026-01-29T09:00:00.000000",
  "report": {
    "date": "2026-01-28",
    "total_tickets": 8,
    "total_violations": 2,
    "response_violations": 2,
    "resolution_violations": 0,
    "violation_rate": 25.0,
    "threshold_percent": 10.0,
    "threshold_exceeded": true,
    "summary": "...",
    "by_priority": [
      {"priority": "critical", "total_tickets": 0, "total_violations": 0, "violation_rate": 0},
      {"priority": "high", "total_tickets": 3, "total_violations": 1, "violation_rate": 33.33},
      {"priority": "medium", "total_tickets": 2, "total_violations": 1, "violation_rate": 50.0},
      {"priority": "low", "total_tickets": 3, "total_violations": 0, "violation_rate": 0}
    ]
  }
}
```

---

#### TC-4.4: Настройка email-уведомлений

**Шаги:**
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/settings/notifications" -Method Put -ContentType "application/json" -Body '{
  "email_recipients": "admin@example.com,manager@example.com",
  "email_enabled": true
}'
```

**Ожидаемый результат:** Настройки сохранены. Email отправляется при наличии корректных SMTP-настроек в `.env`.

---

### Сводная таблица тест-кейсов

| ID | Требование | Описание | Статус |
|----|------------|----------|--------|
| TC-1.1 | SLA-нарушения | Нарушение по времени реакции | - |
| TC-1.2 | SLA-нарушения | Нарушение по времени решения | - |
| TC-1.3 | SLA-нарушения | Тикет без нарушений | - |
| TC-2.1 | Порог уведомлений | Настройка порога | - |
| TC-2.2 | Порог уведомлений | Срабатывание порога | - |
| TC-3.1 | Ежедневный отчёт | Структура отчёта | - |
| TC-3.2 | Ежедневный отчёт | Разбивка по приоритетам | - |
| TC-3.3 | Ежедневный отчёт | Отчёт за дату | - |
| TC-3.4 | Ежедневный отчёт | Отчёт за период | - |
| TC-4.1 | Уведомления | Тестовая отправка webhook | - |
| TC-4.2 | Уведомления | Настройка webhook | - |
| TC-4.3 | Уведомления | Структура payload | - |
| TC-4.4 | Уведомления | Настройка email | - |

## Лицензия

MIT
