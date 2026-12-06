#!/usr/bin/env bash
# 从 backup.sh 生成的 db_*.sql.gz 恢复 PostgreSQL（会清空当前库，需显式确认）。
# 用法：bash restore.sh [备份文件] [--with-data <data_*.tar.gz>]
# 建议先在测试实例演练，再用于生产。
set -euo pipefail
cd "$(dirname "$0")"

BACKUP_DIR=${BACKUP_DIR:-./backups}
PROJECT=${COMPOSE_PROJECT_NAME:-}
COMPOSE=(docker compose)
[ -n "$PROJECT" ] && COMPOSE=(docker compose -p "$PROJECT")

DB_FILE=${1:-}
DATA_FILE=""
if [ "${2:-}" = "--with-data" ]; then DATA_FILE=${3:-}; fi
if [ -z "$DB_FILE" ]; then
  DB_FILE=$(ls -1t "$BACKUP_DIR"/db_*.sql.gz 2>/dev/null | head -1 || true)
fi
if [ -z "$DB_FILE" ] || [ ! -f "$DB_FILE" ]; then
  echo "用法: bash restore.sh <db_YYYYmmdd_HHMMSS.sql.gz> [--with-data <data_*.tar.gz>]"
  echo "可用备份："; ls -1t "$BACKUP_DIR"/db_*.sql.gz 2>/dev/null | head -5 || true
  exit 1
fi

echo "=============================================="
echo "  ⚠️  此操作非常危险，可能导致不可逆的数据丢失！"
echo "  备份文件：$DB_FILE"
echo "  目标实例：${PROJECT:-默认} / $(pwd)"
echo "  将清空 public schema 并用备份覆盖；恢复前会自动再做一份回滚备份。"
echo "=============================================="
read -r -p '确认请输入 RESTORE： ' ans
if [ "$ans" != "RESTORE" ]; then echo "已取消，未改动任何数据"; exit 1; fi

echo "[1/5] 生成回滚备份..."
"${COMPOSE[@]}" exec -T db sh -c 'pg_dump -U "${POSTGRES_USER:-hanpei}" "${POSTGRES_DB:-hanpei_erp}"' \
  | gzip > "$BACKUP_DIR/db_before_restore_$(date +%Y%m%d_%H%M%S).sql.gz" || true

echo "[2/5] 停止后端写入..."
"${COMPOSE[@]}" stop backend >/dev/null 2>&1 || true

echo "[3/5] 清空并重建 public schema..."
"${COMPOSE[@]}" exec -T db sh -c 'psql -U "${POSTGRES_USER:-hanpei}" -d "${POSTGRES_DB:-hanpei_erp}" -v ON_ERROR_STOP=1 -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"'

echo "[4/5] 导入备份..."
gunzip -c "$DB_FILE" | "${COMPOSE[@]}" exec -T db sh -c 'psql -U "${POSTGRES_USER:-hanpei}" -d "${POSTGRES_DB:-hanpei_erp}" -v ON_ERROR_STOP=1'

if [ -n "$DATA_FILE" ] && [ -f "$DATA_FILE" ]; then
  echo "      同时恢复附件与 .env：$DATA_FILE"
  tar xzf "$DATA_FILE" -C .
fi

echo "[5/5] 重启后端并等待健康检查..."
"${COMPOSE[@]}" up -d backend >/dev/null
PORT=$(sed -n 's/^HTTP_PORT=//p' .env 2>/dev/null | head -1)
PORT=${PORT:-80}
for _ in $(seq 1 40); do
  if curl -fsS --max-time 3 "http://127.0.0.1:${PORT}/api/health" >/dev/null 2>&1; then
    echo "恢复完成，服务已就绪（health 200）"; exit 0
  fi
  sleep 1
done
echo "服务未就绪，请查看日志：docker compose logs backend"
exit 1
