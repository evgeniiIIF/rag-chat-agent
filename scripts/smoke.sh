#!/usr/bin/env bash
# T043: живой прогон compose — ответ агента, история после restart, очистка после down + up.
# Запуск из корня проекта: make smoke
set -euo pipefail

cd "$(dirname "$0")/.."  # корень проекта: здесь docker-compose.yml и .env

BASE=http://localhost:8000
SESSION="smoke-$$"        # своя сессия на каждый прогон, чтобы не задеть рабочие
QUESTION="Какая минимальная сумма долга?"

say() { printf '\n=== %s\n' "$1"; }

wait_ready() {
  for _ in $(seq 1 90); do
    if curl -fsS "$BASE/health/readiness" > /dev/null 2>&1; then
      return 0
    fi
    sleep 5
  done
  echo "backend не стал ready за 450 с: смотри docker compose logs backend" >&2
  return 1
}

say "1. ответ агента"
curl -fsS -X POST "$BASE/chat" \
  -H "Content-Type: application/json" \
  -d "{\"question\":\"$QUESTION\",\"session_id\":\"$SESSION\"}"
echo

say "2. история после docker compose restart backend"
docker compose restart backend > /dev/null
wait_ready
HISTORY=$(curl -fsS "$BASE/session/history?session_id=$SESSION")
printf '%s\n' "$HISTORY"

say "3. история после docker compose down + up"
docker compose down > /dev/null
docker compose up -d --wait > /dev/null
wait_ready
EMPTY=$(curl -fsS "$BASE/session/history?session_id=$SESSION")
printf '%s\n' "$EMPTY"

case "$EMPTY" in
  *'"messages":[]'*) echo "OK: T043 пройден — история очищена после пересоздания контейнера" ;;
  *) echo "FAIL: ожидалась пустая история, получено: $EMPTY" >&2; exit 1 ;;
esac
