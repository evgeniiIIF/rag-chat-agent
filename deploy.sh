#!/usr/bin/env bash
# deploy.sh — git push → ssh → disk-preflight → down → reset+clean → build --pull → up → health
# Env: SSH_KEY SSH_USER SSH_HOST REMOTE_DIR BRANCH COMPOSE_FILE DISK_CLEAN_THRESHOLD NGINX_HTTP_PORT
# Значения по умолчанию читаются из ./.env (если есть), затем из окружения.
set -euo pipefail

# --- подтянуть .env (только KEY=VALUE, без экспорта секретов в лог) ---
if [ -f ./.env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

SSH_KEY="${SSH_KEY:-$HOME/.ssh/cloud_ru}"
SSH_USER="${SSH_USER:-user1}"
SSH_HOST="${SSH_HOST:-176.109.103.195}"
REMOTE_DIR="${REMOTE_DIR:-rag-chat-agent}"
BRANCH="${BRANCH:-main}"
COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.prod.yml}"
DISK_CLEAN_THRESHOLD="${DISK_CLEAN_THRESHOLD:-85}"
NGINX_HTTP_PORT="${NGINX_HTTP_PORT:-80}"

usage() {
  cat <<USAGE
usage: ./deploy.sh [--no-push] [--first] [--follow] [--branch <b>] [-h]
  --no-push   не трогать git (код уже на origin)
  --first     на VPS: cp .env.example .env, если .env нет
  --follow    после health-check стримить docker compose logs -f
  --branch b  ветка (default: main)
env (можно в ./.env):
  SSH_KEY SSH_USER SSH_HOST REMOTE_DIR BRANCH COMPOSE_FILE DISK_CLEAN_THRESHOLD NGINX_HTTP_PORT
USAGE
}

NO_PUSH=0; FIRST=0; FOLLOW=0
while [ $# -gt 0 ]; do
  case "$1" in
    --no-push) NO_PUSH=1; shift ;;
    --first)   FIRST=1; shift ;;
    --follow)  FOLLOW=1; shift ;;
    --branch)  BRANCH="${2:?--branch needs value}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown arg: $1" >&2; usage; exit 1 ;;
  esac
done

log() { printf "\033[1;36m▸\033[0m %s\n" "$*"; }
ok()  { printf "\033[1;32m✔\033[0m %s\n" "$*"; }
warn() { printf "\033[1;33m!\033[0m %s\n" "$*"; }
die() { printf "\033[1;31m✖\033[0m %s\n" "$*" >&2; exit 1; }

[ -f "$SSH_KEY" ] || die "ssh key not found: $SSH_KEY"
[ -f "$COMPOSE_FILE" ] || die "compose file not found: $COMPOSE_FILE (нужен prod-файл в корне)"

if [ "$NO_PUSH" -eq 0 ]; then
  log "git: autocommit + push"
  CUR="$(git rev-parse --abbrev-ref HEAD)"
  [ "$CUR" = "$BRANCH" ] || die "ветка $CUR, деплоим $BRANCH → git checkout $BRANCH"
  if [ -n "$(git status --porcelain)" ]; then
    warn "незакоммичено → коммичу: $(git status --porcelain | head -3 | tr "\n" " ")"
    git add -A
    git commit -m "deploy: $(date +"%Y-%m-%d %H:%M")" | sed "s/^/    /"
    ok "committed"
  else
    ok "дерево чистое"
  fi
  git fetch origin "$BRANCH" 2>&1 | sed "s/^/    /" || true
  AHEAD="$(git rev-list --count "origin/$BRANCH..HEAD" 2>/dev/null || echo 1)"
  if [ "$AHEAD" = "0" ]; then
    ok "нечего пушить"
  else
    git push origin "$BRANCH" 2>&1 | sed "s/^/    /" || die "git push не прошёл (конфликт? git pull --rebase)"
    ok "pushed ($AHEAD)"
  fi
fi

# --- доставка локального .env на VPS (секреты не в git; шаблон не перетирает рабочий конфиг) ---
if [ -f ./.env ]; then
  log "scp .env → $SSH_USER@$SSH_HOST:$REMOTE_DIR/.env (с бэкапом)"
  ssh -i "$SSH_KEY" -o ConnectTimeout=10 "$SSH_USER@$SSH_HOST" 'mkdir -p '"$REMOTE_DIR"' && { [ -f '"$REMOTE_DIR"'/.env ] && cp '"$REMOTE_DIR"'/.env '"$REMOTE_DIR"'/.env.bak.$(date +%Y%m%d-%H%M%S) || true; }' 2>&1 | sed "s/^/    /"
  scp -i "$SSH_KEY" -o ConnectTimeout=10 ./.env "$SSH_USER@$SSH_HOST:$REMOTE_DIR/.env" 2>&1 | sed "s/^/    /"
  ok ".env доставлен"
else
  warn "локального .env нет → на VPS будет шаблон .env.example (впиши ключи!)"
fi

log "ssh $SSH_USER@$SSH_HOST → remote deploy"
ssh -i "$SSH_KEY" \
  -o ConnectTimeout=10 -o ServerAliveInterval=15 -o ServerAliveCountMax=4 \
  "$SSH_USER@$SSH_HOST" bash -s -- \
  "$REMOTE_DIR" "$BRANCH" "$COMPOSE_FILE" "$FIRST" "$DISK_CLEAN_THRESHOLD" "$FOLLOW" "$NGINX_HTTP_PORT" <<'REMOTE'
set -euo pipefail

REMOTE_DIR="$1"; BRANCH="$2"; COMPOSE_FILE="$3"; FIRST="$4"; TH="$5"; FOLLOW="${6:-0}"; NGINX_HTTP_PORT="${7:-80}"

DEPLOY_LOG_DIR="${DEPLOY_LOG_DIR:-$HOME/.ragchat-agent-deploy/logs}"
mkdir -p "$DEPLOY_LOG_DIR"
DEPLOY_LOG="$DEPLOY_LOG_DIR/deploy-$(date +%Y%m%d-%H%M%S).log"
exec > >(stdbuf -oL tee -a "$DEPLOY_LOG") 2>&1

log()  { printf "  \033[1;36m▸\033[0m %s\n" "$*"; }
ok()   { printf "  \033[1;32m✔\033[0m %s\n" "$*"; }
warn() { printf "  \033[1;33m!\033[0m %s\n" "$*"; }

dump_diag() {
  [ -n "${COMPOSE_FILE:-}" ] && [ -f "${COMPOSE_FILE:-}" ] || return 0
  echo "  ───── docker compose ps -a ─────"
  docker compose -f "$COMPOSE_FILE" ps -a 2>&1 | sed "s/^/    /" || true
  echo "  ───── docker compose logs --tail=80 ─────"
  docker compose -f "$COMPOSE_FILE" logs --tail=80 2>&1 | sed "s/^/    /" || true
}
die() { printf "  \033[1;31m✖\033[0m %s\n" "$*" >&2; dump_diag; exit 1; }

PS4="+ [\t] L${BASH_SOURCE:-stdin}:${LINENO}> "
set -x
trap 'rc=$?; printf "  \033[1;31m✖\033[0m FAIL exit=%s строка=%s: %s\n" "$rc" "$LINENO" "$BASH_COMMAND" >&2; dump_diag; exit "$rc"' ERR

disk_mounts() { { echo /; echo /home; echo "$HOME"; } | sort -u | while read -r m; do df --output=target,pcent "$m" 2>/dev/null | tail -1; done; }
disk_max_pct() { disk_mounts | awk "{gsub(\"%\",\"\",\$2); if (\$2+0>m) m=\$2+0} END {print m}"; }
disk_report()  { disk_mounts | sed "s/^/      /"; }
cleanup_disk() {
  if [ "${1:-0}" = "1" ]; then
    warn "агрессивная чистка: builder + неиспользуемые образы + journal + apt"
    docker builder prune -af >/dev/null 2>&1 || true
    docker system prune -af >/dev/null 2>&1 || true
    sudo -n journalctl --vacuum-size=100M >/dev/null 2>&1 || true
    sudo -n apt-get clean >/dev/null 2>&1 || true
  else
    docker builder prune -f >/dev/null 2>&1 || true
    docker image prune -f >/dev/null 2>&1 || true
  fi
}
try_build() { docker compose -f "$COMPOSE_FILE" build --pull --progress=plain 2>&1 | stdbuf -oL sed -u "s/^/    /"; }
build_with_retry() {
  try_build && return 0
  warn "build упал (вероятно no space left) → чистка + 1 повтор"
  cleanup_disk 1; disk_report; try_build
}
disk_info() { df -h / | tail -1 | awk "{print \$3\" / \"\$2\" (\"\$5\")\"}"; }

echo "──────────────────────────────────────────────"
echo " host: $(hostname) · dir: $REMOTE_DIR · branch: $BRANCH · compose: $COMPOSE_FILE"
echo "──────────────────────────────────────────────"

[ -n "$REMOTE_DIR" ] || die "REMOTE_DIR empty"

# --- clone или обновление (HTTPS, без SSH-ключей) ---
if [ ! -d "$REMOTE_DIR/.git" ]; then
  warn "папки $REMOTE_DIR нет (или не git) → git clone по HTTPS (ветка $BRANCH)"
  rm -rf "$REMOTE_DIR"
  git clone -b "$BRANCH" https://github.com/evgeniiIIF/rag-chat-agent.git "$REMOTE_DIR" 2>&1 | sed "s/^/    /"
  ok "cloned $REMOTE_DIR"
else
  warn "папка $REMOTE_DIR уже есть → git fetch + reset --hard origin/$BRANCH"
  git -C "$REMOTE_DIR" fetch origin "$BRANCH" 2>&1 | sed "s/^/    /"
  git -C "$REMOTE_DIR" reset --hard "origin/$BRANCH" 2>&1 | sed "s/^/    /"
  git -C "$REMOTE_DIR" clean -fd -e .env -e .env.prod 2>&1 | sed "s/^/    /" || true
  ok "updated $REMOTE_DIR"
fi
cd "$REMOTE_DIR" || die "cd $REMOTE_DIR failed"

log "preflight: диск"
disk_report
P=$(disk_max_pct)
echo "    максимум: ${P}% (порог ${TH}%)"
cleanup_disk 0
if [ "${P:-0}" -ge "$TH" ]; then
  warn "раздел ≥ ${TH}% → агрессивная чистка"
  cleanup_disk 1; disk_report
  [ "$(disk_max_pct)" -lt "$TH" ] || die "диск всё ещё ≥ ${TH}% — освободи место руками"
fi
ok "диск ок: $(disk_info)"

log "down --remove-orphans"
docker compose -f "$COMPOSE_FILE" down --remove-orphans 2>&1 | sed "s/^/    /" || true
ok "containers stopped"

log "git fetch --prune · reset --hard · clean -fd (keep .env*)"
git fetch --all --prune 2>&1 | sed "s/^/    /" || true
git reset --hard "origin/$BRANCH" 2>&1 | sed "s/^/    /"
git clean -fd -e .env -e .env.prod 2>&1 | sed "s/^/    /" || true
ok "code at $(git rev-parse --short HEAD) · $(git log -1 --pretty=%s)"

if [ ! -f .env ]; then
  warn ".env нет на VPS → cp .env.example .env (локальный .env не доставлен)"
  cp .env.example .env
  warn "⚠ .env из шаблона. Впиши реальный OPENAI_API_KEY: nano $REMOTE_DIR/.env"
fi
ok ".env present"

export NGINX_HTTP_PORT
log "build --pull"
build_with_retry
ok "images built"

log "cleanup: удаляю старые контейнеры по именам (idempotent)"
for c in ragchat_nginx ragchat_backend ragchat_frontend; do
  docker rm -f "$c" >/dev/null 2>&1 || true
done
ok "old containers removed (если были)"

log "up -d --wait --remove-orphans"
docker compose -f "$COMPOSE_FILE" up -d --wait --remove-orphans 2>&1 | sed "s/^/    /"
ok "containers started"

log "health check (nginx /healthz)"
HITS=0
for i in $(seq 1 40); do
  if curl -fsS "http://localhost:${NGINX_HTTP_PORT}/healthz" >/dev/null 2>&1; then
    ok "/healthz ok (attempt $i)"
    HITS=1; break
  fi
  warn "waiting ($i/40)…"; sleep 3
done
[ "$HITS" -eq 1 ] || die "health check failed (~120s)"

# Дополнительно: готовность backend через nginx (readiness)
for i in $(seq 1 20); do
  if curl -fsS "http://localhost:${NGINX_HTTP_PORT}/api/health/readiness" >/dev/null 2>&1; then
    ok "/api/health/readiness ok"
    break
  fi
  [ "$i" = "20" ] && warn "readiness не ответил за ~60s (проверь логи backend)"
  sleep 3
done

log "final state"
docker compose -f "$COMPOSE_FILE" ps 2>&1 | sed "s/^/    /"
echo "    /: $(disk_info)"
echo "    deploy log: $DEPLOY_LOG"
ok "deploy done"

if [ "$FOLLOW" = "1" ]; then
  log "docker compose logs -f (Ctrl-C — выйти)"
  docker compose -f "$COMPOSE_FILE" logs -f --tail=100
fi
REMOTE

ok "deployed: http://$SSH_HOST:${NGINX_HTTP_PORT}/"
echo "   logs: ssh -i $SSH_KEY $SSH_USER@$SSH_HOST \"cd $REMOTE_DIR && docker compose -f $COMPOSE_FILE logs -f\""
