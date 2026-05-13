# Журнал промптов (Лаб. 12)

Фиксируйте сюда все промпты к ИИ и краткий итог (принято / доработано). Ниже — примеры из реализации варианта 9.

## Промпт 1 — каркас FastAPI + домен доставки еды

**Текст (сжатый):** «FastAPI + SQLAlchemy 2, JWT с ролями customer/courier/admin, сущности Restaurant, Dish, Order, OrderItem, CourierProfile, OrderTrackingEvent; CRUD ресторанов и блюд только admin; заказ клиентом; смена статусов с валидацией переходов; назначение курьера admin; отчёты top-dishes и courier-load.»

**Результат:** принят с итерациями (см. CODE_REVIEW.md).

## Промпт 2 — тесты pytest + coverage ≥90%

**Текст:** см. [PROMPTS_FOR_TESTS.md](PROMPTS_FOR_TESTS.md).

**Результат:** добавлены `tests/test_api.py`, `test_coverage_extra.py`, `test_order_logic.py`, в `pytest.ini` задан `--cov-fail-under=90`.

## Промпт 4 — CI и комментарий к PR

В репозитории настроен workflow с **Google Gemini API**: в GitHub Actions добавьте secret `GEMINI_API_KEY` (ключ из [Google AI Studio](https://aistudio.google.com/apikey)). Опционально переменная репозитория `GEMINI_MODEL` (например `gemini-2.0-flash`). Скрипт: `.github/scripts/pr_ai_summary.py`.

## Неудачная попытка (пример для отчёта)

**Промпт:** «Напиши Depends(CurrentUser) как `user: User = Depends(CurrentUser)`».

**Проблема:** двойная обёртка `Depends`, FastAPI ожидал поля `args`/`kwargs` в query — 422.

**Исправление:** использовать аннотацию `user: CurrentUser` без внешнего `Depends`.
