# backend/src

Два корня: `core/` — переносимое (ничего не знает про КЦ), `app/` — приложение.

## Логика (граф)

```text
`app.main.app` → `AppFactory.create()`
 ├─ `core` — настройки (`get_settings`), логи, трассировка, RAG, агент, история
 └─ `app`  — FastAPI, `ChatService`, документ КЦ, промпт, имя инструмента
```

Зависимость одна: `app` → `core`. Обратного импорта нет — поэтому `core/` копируется в новый проект целиком.

- `core/` — см. `core/README.md`
- `app/` — см. `app/README.md`
