# Очередь обращений

Fullstack-сервис для создания обращений и асинхронного отображения результата
их обработки.

## Стек и выбор

- **Backend:** Python 3.12+, FastAPI, Pydantic, SQLAlchemy 2.0, Alembic.
- **Хранилище:** PostgreSQL — реляционная модель с транзакциями, UUID и
  индексом для фильтра по статусу и сортировки.
- **Фоновые задачи:** Celery + Redis — отдельный worker, повторные задачи и
  ограниченные retry с backoff.
- **Frontend:** Vue 3 Composition API, TypeScript, Vite, Pinia, Vue Router,
  Axios и адаптивный CSS.
- **Бонусы:** `/health`, Prometheus `/metrics`, GitHub Actions и best-effort
  LLM-категоризация с локальным fallback.
- **Проверки:** Pytest, Vitest, Ruff, TypeScript (`vue-tsc`).

FastAPI выбран за типизированные REST-контракты и OpenAPI из схем, Vue 3 —
за небольшой интерфейс без лишнего клиентского фреймворка. PostgreSQL хранит
истинный статус задачи, Redis используется только как брокер, поэтому очередь
не заменяет постоянное хранилище.

## Архитектура

```text
Браузер ── /api через Vite proxy ──> FastAPI ──> PostgreSQL
                                       │
                                       └──> Redis broker ──> Celery worker
                                                                  │
                                                                  └── PostgreSQL
```

FastAPI проверяет входные данные, сервис создаёт запись `queued` и публикует
задачу с её UUID. Worker атомарно забирает запись, переводит её в `processing`,
имитирует обработку 2–5 секунд и сохраняет `done` либо `failed`. Интерфейс
обновляет список и карточку polling-запросами раз в 2,5 секунды. Frontend не
создаёт новые задачи при polling.

После успешной обработки отдельная Celery-задача классифицирует обращение и
сохраняет категорию. Поэтому медленный или недоступный LLM не задерживает
переход обращения в `done`.

Основные каталоги:

```text
backend/
├── app/
│   ├── api/                 # HTTP endpoints
│   ├── core/                # настройки, DB session, ошибки и логирование
│   ├── models/              # SQLAlchemy-модели
│   ├── repositories/        # запросы к PostgreSQL
│   ├── schemas/             # Pydantic-контракты
│   ├── services/            # создание, переходы и категоризация
│   └── worker/              # Celery app и задачи
├── alembic/                 # схема и seed-данные
└── tests/                   # API, состояния и worker
frontend/
└── src/
    ├── components/          # форма, таблица, badge статуса
    ├── pages/               # список и карточка
    ├── router/              # маршруты Vue Router
    ├── services/            # Axios и API-функции
    ├── stores/              # Pinia
    ├── types/               # модели API
    └── styles/              # адаптивные стили
scripts/test.sh              # единый запуск тестов и сборки
docker-compose.yml           # backend, frontend, PostgreSQL, Redis, worker
```

В `requests` хранятся UUID, `title`, `description`, `status`, nullable
`error_message`, nullable `category`, `created_at` и `updated_at`. Составной индекс
`(status, created_at)` поддерживает фильтрацию и сортировку по дате. В списке
нет связанных сущностей: выполняются запрос страницы и отдельный `COUNT`, без
N+1 загрузок.

## Запуск

Требуется Docker Engine с Compose plugin:

```bash
docker compose up --build
```

Откройте frontend: <http://localhost:5173>. REST API и OpenAPI:
<http://localhost:8000/api/requests> и <http://localhost:8000/docs>.

Compose запускает PostgreSQL и Redis с healthcheck. Backend ждёт их готовности,
выполняет `alembic upgrade head` в entrypoint и только затем запускает FastAPI.
Worker и frontend ждут успешного healthcheck backend. Между контейнерами
используются адреса сервисов `db`, `redis` и `backend` в общей Compose-сети.
Для локальной разработки с собственными значениями скопируйте `.env.example`
в `.env` и измените переменные. Значение пароля из примера — только локальный
placeholder, не производственный секрет.

Без `LLM_API_KEY` категоризация работает в локальном mock-режиме на простых
правилах для категорий `account`, `billing`, `technical` и `other`. С ключом
worker отправляет ограниченный по времени запрос к OpenAI-совместимому
chat-completions API. Базовый rate limit — 30 внешних запросов в минуту,
счётчик хранится в Redis. Ошибка, таймаут, превышение лимита или неожиданный
ответ модели приводят к mock-категории; основная обработка обращения при этом
остаётся успешной. Ключ задаётся только через `LLM_API_KEY`, его не нужно
добавлять в репозиторий.

На первом запуске миграция создаёт таблицу, индекс и две демонстрационные
записи: завершённую и неуспешную. Они позволяют сразу увидеть разные статусы.

## REST API

Все endpoints имеют префикс `/api`:

### Создать обращение

```http
POST /api/requests
Content-Type: application/json

{
  "title": "Не получается войти",
  "description": "После сброса пароля вход не работает."
}
```

Ответ `201 Created` содержит UUID, поля обращения и начальный статус `queued`.
Пустые поля, title длиннее 200 символов или description длиннее 10 000
символов дают `422 Unprocessable Entity`.

### Список, фильтр и пагинация

```http
GET /api/requests?status=processing&limit=20&offset=0&created_order=desc
```

`status` необязателен (`queued`, `processing`, `done`, `failed`), `limit` —
1–100, `offset` — от 0. `created_order` принимает `desc` (по умолчанию) или
`asc`; при одинаковой дате порядок стабилизируется по UUID. Заголовок «Дата
создания» переключает направление сортировки.

```json
{
  "items": [
    {
      "id": "8dc30f99-6b75-47d2-b448-90a67933b761",
      "title": "Пример обращения",
      "description": "Описание",
      "status": "processing",
      "error_message": null,
      "created_at": "2026-12-02T10:00:00Z",
      "updated_at": "2026-12-02T10:00:01Z"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

### Получить карточку

```http
GET /api/requests/8dc30f99-6b75-47d2-b448-90a67933b761
```

Ответ содержит те же поля одной записи; несуществующий UUID даёт `404`.
Недопустимый переход состояния преобразуется централизованным обработчиком в
`409 Conflict`. Отдельного публичного endpoint для ручного изменения статуса
нет: в этой версии переходы выполняют сервис и worker.

### Health и метрики

```http
GET /health
GET /metrics
```

`/health` проверяет PostgreSQL и Redis: отвечает `200`, когда обе зависимости
доступны, иначе `503` с результатом каждой проверки. `/metrics` экспортирует
HTTP request counters и duration в формате Prometheus; неизвестные URL
сгруппированы, чтобы не создавать метрики с высокой кардинальностью.

## Retry, идемпотентность и отказы

- Worker получает только ID существующей записи. Атомарный условный `UPDATE`
  переводит `queued → processing`; при конкуренции нескольких worker только
  один увидит успешно захваченную строку.
- Повторная задача пропускает состояния `done` и `failed`. Для задачи,
  повторно доставленной Redis после потери worker, разрешено повторно захватить
  оставшееся `processing`-обращение.
- Ошибка обработки сохраняется и логируется. Celery делает до трёх retry с
  экспоненциальной задержкой; после последней попытки статус становится
  `failed`.
- Позднее подтверждение Celery и Redis visibility timeout 60 секунд позволяют
  повторно доставить задачу после потери worker. Доставка — at-least-once, а
  не exactly-once; внешнему побочному эффекту потребуется собственный
  idempotency key.
- Создание записи и публикация в Redis не входят в общую транзакцию. Если
  отправка задачи не удалась, API сохраняет обращение как `failed` с причиной.
  Transactional outbox не добавлялся, чтобы не усложнять тестовое решение.

## Тесты и проверки

Для backend-тестов нужна только изолированная in-memory SQLite БД; внешние
сервисы, API и очередь в тестах не требуются. Полный набор backend и frontend
проверок запускается одной командой после установки зависимостей:

```bash
python3 -m pip install -e 'backend[dev]'
cd frontend && npm ci && cd ..
sh scripts/test.sh
```

Или отдельно:

```bash
cd backend
python3 -m pytest -q
python3 -m ruff check app tests alembic

cd ../frontend
npm test
npm run build
```

Backend-тесты проверяют разрешённые переходы и конфликт `409`, retry/backoff,
финальный `failed` с причиной, дублирующую доставку, API create/list/filter/get,
валидацию, 404 и pagination, health-зависимости, метрики, mock/LLM/fallback и
сохранение категории — сверяя состояние БД. Frontend-тесты проверяют store,
сетевую ошибку, отображение статуса и русские формы счётчика. GitHub Actions
запускает Ruff, Pytest, проверку генерации миграции, Vitest и production build
для push и pull request.

## Компромиссы, AI и границы сдачи

- Обработка задачи демонстрационная: реальная бизнес-операция заменена
  задержкой 2–5 секунд.
- В этой версии нет авторизации, endpoint ручного retry и дедупликации
  повторных HTTP POST через `Idempotency-Key`.
- В mock-режиме категоризация основана на небольшом словаре, не заменяет
  полноценную модель и подходит только для демонстрации безопасного fallback.
- Счётчик rate limit Redis использует фиксированное минутное окно, а не
  скользящее. При недоступности Redis внешний LLM-вызов блокируется и
  используется mock-категория.
- AI-ассистент использовался при подготовке кода, тестов и документации.
  Реализацию проверяли чтением итогового кода, backend/frontend-тестами,
  Ruff, TypeScript-сборкой, проверкой миграций и локальным Compose smoke test
  API, PostgreSQL, Redis, worker и polling. Внешний LLM протестирован
  контролируемыми unit-тестами; секрет и внешний API для проверок не нужны.
