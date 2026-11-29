# Спецификации изделий

Приложение ведёт справочник изделий, хранит редакции материальных спецификаций, раскрывает состав на всю глубину и рассчитывает нормы расхода. В журнале можно посмотреть основное и сопутствующие изменения и выпустить группу целиком.

## Локальный запуск на Windows

Из корня проекта выполни команды в PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

- Приложение открывается на [127.0.0.1:8000](http://127.0.0.1:8000).
- Swagger открывается на [127.0.0.1:8000/api/docs](http://127.0.0.1:8000/api/docs).
- При первом запуске создаётся SQLite-файл `data/lab.sqlite3` с контрольным примером шкафа. Путь к другой SQLite-базе можно указать в `DATABASE_URL`, например `sqlite:///./data/other.sqlite3`.

## Структура проекта

- `backend/main.py` — точка входа FastAPI. `backend/routers/` содержит HTTP-маршруты, `backend/services/` — расчёты и правила изменений, `backend/database/` — сессии и начальные данные. Модели SQLAlchemy и схемы Pydantic разложены по предметным модулям в `backend/models/` и `backend/schemas/`.
- `frontend/index.html` подключает `frontend/css/styles.css` и `frontend/js/main.js`. В `frontend/js/features/` находятся модули справочника, спецификаций и журнала изменений.

## Запуск через Docker и Nginx

```powershell
docker compose up --build -d
docker compose exec nginx nginx -t
```

Интерфейс доступен на [localhost](http://localhost), Swagger на [localhost/api/docs](http://localhost/api/docs). Nginx раздаёт `frontend/` и направляет запросы `/api/` в FastAPI. SQLite-файл сохраняется в томе `lab-data`.

## Проверка контрольного примера

1. Открой **Шкаф**, вкладку **Сводные нормы**, выбери класс **Стандартные изделия**. Для одного шкафа норма винтов М6×10 составляет 40 штук.
2. Во вкладке **Изменения** выбери **Полка · 01030000** и нажми **Сформировать изменение**. Укажи код `ИЗМ-001`, причину и автора. В строке № 2 измени норму винтов с 4 на 6.
3. Открой появившийся в журнале черновик и сравни позиции до и после изменения. Нажми **Выпустить группу**. Для текущей редакции шкафа норма станет 46. Первая редакция по-прежнему покажет 40.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
