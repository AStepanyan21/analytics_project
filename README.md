# Аналитика товаров Wildberries

Сервис собирает товары с Wildberries по поисковому запросу, сохраняет их в PostgreSQL и показывает аналитику: таблицу с фильтрами и сортировкой, гистограмму цен и график зависимости скидки от рейтинга.

![CI](https://github.com/AStepanyan21/analytics_project/actions/workflows/ci.yml/badge.svg)

**Стек:** Python 3.11, Django 5.2, Django REST Framework, django-filter, drf-spectacular, httpx (async), PostgreSQL, React 19, Vite, Recharts, Bootstrap 5, Docker, pytest, Vitest.

---

## Быстрый старт (Docker)

```bash
git clone https://github.com/AStepanyan21/analytics_project
cd analytics_project
docker compose up --build -d

# наполнить базу
docker compose exec web python manage.py parse_wb_async "ноутбук" --pages 5
# или, если WB недоступен (отвечает 403 из-за рубежа), сгенерировать демо-данные
docker compose exec web python manage.py seed_demo --count 300
```

`seed_demo` создаёт товары в отдельном диапазоне артикулов. Повторный запуск пересоздаёт их, а `--clear` удаляет только демо-товары.

- Дашборд: http://localhost:8000/
- Swagger: http://localhost:8000/api/docs/
- OpenAPI-схема: http://localhost:8000/api/schema/

Миграции применяются автоматически при старте контейнера (`docker-entrypoint.sh`), фронтенд собирается внутри образа (multi-stage build), статика раздаётся WhiteNoise.

## Локальная разработка

```bash
cp .env.example .env          # при необходимости поправить параметры БД
make install                  # poetry install + npm ci
docker compose up -d db       # или свой PostgreSQL; если 5432 занят — DB_HOST_PORT=5433 и DB_PORT=5433 в .env
poetry run python manage.py migrate
make run                      # http://127.0.0.1:8000/
```

Фронтенд с hot reload: `cd frontend-src && npm run dev`. Vite проксирует `/api` на Django (`:8000`). Собранный бандл лежит в `static/frontend/` и закоммичен, поэтому Django-страница работает и без Node.js. После изменений фронтенда нужно выполнить `make build-frontend`.

## Парсер

```bash
poetry run python manage.py parse_wb_async "<запрос>" [--pages 3] [--concurrency 3]
# или
make parse QUERY="смартфон" PAGES=5
```

- Страницы загружаются асинхронно и параллельно, число одновременных запросов ограничено `--concurrency` (semaphore).
- Ответы `429` и `5xx`, сетевые ошибки и битый JSON повторяются с экспоненциальной задержкой. Ошибки `4xx` сразу считаются фатальными для страницы.
- Если одна страница не загрузилась, остальные всё равно сохраняются. Номера упавших страниц выводятся в конце. Команда завершается с ошибкой, только если не загрузилась ни одна страница.
- Сохранение идёт одним upsert'ом на страницу (`bulk_create(update_conflicts=True)` по `nm_id`): новые товары добавляются, у существующих обновляются цены, рейтинг и количество отзывов.
- Поддерживаются оба формата ответа WB: старый (`data.products[].priceU/salePriceU`) и новый (`products[].sizes[].price.basic/product`). Цены переводятся из копеек в рубли.
- URL поиска, регион и параметры ретраев настраиваются через переменные окружения (`WB_SEARCH_URL`, `WB_DEST`, `WB_MAX_RETRIES`, ...). WB периодически меняет версию API и может отвечать `403` на запросы из-за рубежа.

## API

| Метод | URL | Описание |
|---|---|---|
| GET | `/api/products/` | список товаров с фильтрами, поиском, сортировкой и пагинацией |
| GET | `/api/products/{id}/` | один товар |
| GET | `/api/products/stats/` | агрегаты для графиков, принимает те же фильтры |

**Параметры фильтрации:** `min_price`, `max_price`, `min_rating`, `min_reviews`, `search` (по названию).
**Сортировка:** `ordering=price|-price|discounted_price|discount_percent|rating|reviews_count|name|created_at`.
**Пагинация:** `limit` (по умолчанию 20, максимум 100) и `offset`.

```bash
curl "http://localhost:8000/api/products/?min_price=1000&max_price=50000&min_rating=4.5&min_reviews=100&ordering=-discount_percent"
curl "http://localhost:8000/api/products/stats/?min_rating=4.5"
```

Ответ `stats`:

```json
{
  "summary": {"count": 38, "avg_price": "41976.00", "avg_discounted_price": "31902.14",
              "avg_discount_percent": "23.43", "avg_rating": 4.74},
  "price_bounds": {"min": "1411.00", "max": "88158.00"},
  "price_histogram": [{"range_start": "0.00", "range_end": "10000.00", "count": 3}],
  "discount_by_rating": [{"rating": 4.5, "avg_discount_percent": "26.41", "count": 6}]
}
```

## Архитектура и решения

```
analytics_project/        настройки Django (settings.py, settings_test.py для тестов)
products/
  models.py               Product + ProductQuerySet.with_discount() (скидка в % считается в БД)
  filters.py              ProductFilter: min/max_price, min_rating, min_reviews
  views.py                ProductViewSet (read-only) + action stats
  services/wildberries.py клиент WB, разбор ответа, upsert в БД
  services/stats.py       агрегаты для графиков (гистограмма, скидка по рейтингу)
  management/commands/    parse_wb_async: тонкая CLI-обёртка над сервисом
frontend-src/src/         React: App, components/, charts/, api.js
```

- **Графики считаются на бэкенде.** `/api/products/stats/` агрегирует данные в БД по всей отфильтрованной выборке, а не по текущей странице таблицы. Поэтому графики корректны при любом объёме данных, а фронтенд не тянет тысячи строк.
- **Гистограмма** строится по «красивым» интервалам (шаг 1/2/2.5/5 × 10ⁿ), которые подстраиваются под диапазон цен в выборке.
- **«Скидка vs рейтинг»** показывает среднюю скидку для каждого значения рейтинга. Товары без рейтинга (0) исключены, иначе они искажают и график, и средний рейтинг.
- **Фронтенд:** фильтры применяются сразу, с debounce 400 мс и без кнопки «Применить». Устаревшие запросы отменяются через `AbortController`. Сортировка серверная, по клику на заголовок столбца (по возрастанию, по убыванию, сброс). Таблица и графики загружаются вместе и всегда соответствуют одним и тем же фильтрам. Диапазон слайдера цены берётся из данных (`price_bounds`).
- **Индексы** на всех полях, по которым идёт фильтрация и сортировка.
- **Конфигурация** только через переменные окружения. Без `SECRET_KEY` приложение не стартует при `DEBUG=False`.

## Тесты и качество кода

```bash
make test             # backend (pytest) + frontend (vitest)
make test-backend
make test-frontend
make lint             # black, isort, mypy, проверка незакоммиченных миграций
make format

# один тест
poetry run pytest products/test_parser.py::test_client_retries_retryable_statuses
cd frontend-src && npx vitest run src/components/ProductTable.test.jsx
```

Бэкенд-тесты запускаются на SQLite in-memory (`analytics_project/settings_test.py`), PostgreSQL для них не нужен. HTTP-запросы к WB подменяются через `httpx.MockTransport`, поэтому сеть не используется.

CI (GitHub Actions) запускает линтеры и тесты бэкенда, тесты и сборку фронтенда, а также smoke-тест `docker compose` с реальным PostgreSQL.

## Что можно улучшить

- Периодический парсинг по расписанию (Celery beat или cron) и запуск парсинга из UI.
- Привязка товаров к поисковому запросу и история цен (отдельная таблица снимков).
- Кэширование `stats` и E2E-тесты (Playwright).
