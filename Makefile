# Одна команда проверки на весь проект. Из корня: make check
# Быстро, без e2e и аудита: make check-fast
.DEFAULT_GOAL := check

.PHONY: check check-fast backend-check frontend-check e2e audit smoke up down

check: check-fast e2e audit  # то же, что гоняет CI

check-fast: backend-check frontend-check  # линтеры, типы, юнит- и api-тесты

backend-check:  # линтер + формат + типы + тесты с покрытием
	cd backend && uv run ruff check src tests
	cd backend && uv run ruff format --check src tests
	cd backend && uv run mypy
	cd backend && uv run pytest -q

frontend-check:  # eslint + tsc + vitest (один скрипт в package.json)
	cd frontend && npm run check

e2e:  # playwright сам поднимает dev-сервер (webServer в playwright.config.ts)
	cd frontend && npm run e2e

audit:  # известные уязвимости зависимостей
	cd backend && uv run --with pip-audit pip-audit
	cd frontend && npm audit --audit-level=high

smoke:  # T043: живой прогон — ответ агента, история после restart, очистка после down + up
	bash scripts/smoke.sh

up:  # весь проект в контейнерах
	docker compose up --build --wait

down:
	docker compose down
