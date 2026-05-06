# Semantic Search Engine для GNSS/INS данных

REST API-сервис для обработки запросов на естественном языке к навигационным данным беспилотного тягача.

Сервис принимает текстовый запрос, классифицирует его через LLM/OpenRouter в один из поддерживаемых intent'ов, выполняет расчёты по `data.csv` и возвращает JSON.

## Возможности

Поддерживаются следующие сценарии:

| intent | описание |
| --- | --- |
| `max_speed` | максимальная горизонтальная скорость, timestamp и координаты |
| `bad_quality` | точки с плохим качеством позиционирования: `pos_type__type == 19` |
| `twilight_position` | положения в сумерках: 16:00–19:00 Moscow UTC+3 |
| `hard_braking` | участки резкого торможения: `acceleration_ms2 < -2.0` |
| `m11_route` | точки в пределах геобокса трассы М11 |
| `unknown` | неподдерживаемый запрос |

LLM используется только для классификации запроса. Все вычисления выполняются детерминированным Python-кодом.

## Архитектура

```text
natural language query
    -> OpenRouter LLM intent classification
    -> deterministic Python handler
    -> JSON response
````

Если OpenRouter недоступен или ключ не задан, используется fallback parser на правилах.

## Стек

* Python 3.10+
* FastAPI
* Pandas
* NumPy
* httpx
* Pydantic
* pytest
* Docker / docker-compose

## Переменные окружения

Создайте файл `.env` по примеру `.env.example`:

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=openai/gpt-oss-120b:free
DATA_PATH=data.csv
```

Если `OPENROUTER_API_KEY` не задан, сервис продолжит работать через fallback parser.

## Локальный запуск

### 1. Создать виртуальное окружение

Windows cmd:

```bat
python -m venv .venv
.venv\Scripts\activate
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Установить зависимости

```bash
pip install -r requirements.txt
```

### 3. Запустить сервис

```bash
uvicorn app.main:app --reload
```

API будет доступно по адресу:

```text
http://127.0.0.1:8000
```

Swagger UI:

```text
http://127.0.0.1:8000/docs
```

## Запуск через Docker

```bash
docker compose up --build
```

После запуска:

```text
http://127.0.0.1:8000/docs
```

Остановить контейнер:

```bash
docker compose down
```

## Проверка API

### Healthcheck

```bash
curl http://127.0.0.1:8000/health
```

Ответ:

```json
{
  "status": "ok"
}
```

### Summary данных

```bash
curl http://127.0.0.1:8000/data/summary
```

Пример ответа:

```json
{
  "status": "ok",
  "rows": 8127,
  "max_speed_kmh": 89.772,
  "min_acceleration_ms2": -2.206,
  "max_acceleration_ms2": 1.302
}
```

## Основной endpoint

```http
POST /query
```

Тело запроса:

```json
{
  "query": "Какая была максимальная скорость?"
}
```

Общий формат успешного ответа:

```json
{
  "status": "success",
  "query": "Какая была максимальная скорость?",
  "intent": "max_speed",
  "result": {},
  "metadata": {
    "llm_used": true,
    "fallback_used": false,
    "parser": "openrouter"
  }
}
```

## Примеры запросов

### 1. Максимальная скорость

```json
{
  "query": "Какая была максимальная скорость?"
}
```

Пример результата:

```json
{
  "status": "success",
  "intent": "max_speed",
  "result": {
    "max_speed": 89.772,
    "units": "km/h",
    "timestamp": "2023-11-14 13:11:32.064834552+03:00",
    "latitude": 59.353101205,
    "longitude": 31.058474642
  }
}
```

### 2. Плохое качество позиционирования

```json
{
  "query": "Покажи все моменты, когда качество позиционирования было плохим"
}
```

Пример результата:

```json
{
  "status": "success",
  "intent": "bad_quality",
  "result": {
    "total_points": 65,
    "returned_points": 65,
    "limit": 100,
    "percentage_of_trip": 0.8,
    "condition": "pos_type__type == 19"
  }
}
```

### 3. Положение в сумерках

```json
{
  "query": "Получить положение тягача в сумерках"
}
```

Пример результата:

```json
{
  "status": "success",
  "intent": "twilight_position",
  "result": {
    "total_points": 0,
    "returned_points": 0,
    "limit": 100,
    "time_window": "16:00-19:00 Moscow UTC+3",
    "points": []
  }
}
```

На предоставленном датасете этот результат может быть пустым, так как данные находятся вне интервала 16:00–19:00 Moscow UTC+3.

### 4. Резкое торможение

```json
{
  "query": "Найди участки, где тягач резко тормозил"
}
```

Результат содержит события с `acceleration_ms2 < -2.0`.

### 5. Трасса М11

```json
{
  "query": "Когда тягач находился в пределах трассы М11?"
}
```

Используется геобокс из задания:

```text
latitude: 55.5–60.0
longitude: 30.0–37.5
```

## Похожие формулировки

LLM классифицирует не только точные фразы из задания, но и похожие:

| запрос                         | intent              |
| ------------------------------ | ------------------- |
| `максималка`                   | `max_speed`         |
| `top speed`                    | `max_speed`         |
| `где fix терялся?`             | `bad_quality`       |
| `на закате где был тягач?`     | `twilight_position` |
| `где было сильное замедление?` | `hard_braking`      |
| `по трассе М11`                | `m11_route`         |

## Неподдерживаемые запросы

Если запрос не относится к поддерживаемым сценариям, сервис возвращает controlled error:

```json
{
  "status": "error",
  "error": {
    "code": "unsupported_query",
    "message": "Запрос не относится к поддерживаемым сценариям аналитики."
  }
}
```

## Тесты

Запуск тестов:

```bash
python -m pytest
```

## Примечания по данным

В предоставленном `data.csv` поле `_timestamp` хранится в наносекундах Unix time.

Для временного анализа timestamp приводится к timezone `Europe/Moscow`.

Производные поля:

```text
horizontal_speed_ms = sqrt(north_velocity^2 + east_velocity^2)
horizontal_speed_kmh = horizontal_speed_ms * 3.6
acceleration_ms2 = diff(horizontal_speed_ms) / diff(timestamp_seconds)
hour_moscow = datetime_moscow.hour
```

