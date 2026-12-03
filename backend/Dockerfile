# Образ приложения: зависимости отдельным слоем (кеш), код копируется после, runtime — без root.
FROM python:3.12-slim AS base

WORKDIR /app
ENV PYTHONUNBUFFERED=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:$PATH"

# uv ставим из PyPI
RUN pip install --no-cache-dir uv

# зависимости (слой пересобирается только при смене pyproject.toml или uv.lock)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# код и установка проекта
COPY src ./src
RUN uv sync --frozen --no-dev

# runtime-пользователь без прав root; .state создаём заранее — туда пишется история
RUN useradd --create-home --uid 10001 app \
    && mkdir -p /app/.state /app/.artifacts \
    && chown -R app:app /app
USER app

EXPOSE 8000
# Docker и compose видят готовность по /health/readiness (история отвечает), а не только по процессу
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://localhost:8000/health/readiness')"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
