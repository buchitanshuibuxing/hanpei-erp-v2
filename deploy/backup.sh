#!/usr/bin/env bash
# Hanpei ERP 数据备份（可挂 cron：每天凌晨 2 点执行）
# crontab -e 添加：0 2 * * * bash /opt/hanpei-erp/deploy/backup.sh >> /var/log/hanpei-backup.log 2>&1
set -e
cd "$(dirname "$0")"

DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR=${BACKUP_DIR:-./backups}
# 与 install.sh 的 COMPOSE_PROJECT_NAME 保持一致；未显式设置时用部署目录名。
PROJECT=${COMPOSE_PROJECT_NAME:-$(basename "$(cd .. && pwd)")}
compose() { docker compose -p "$PROJECT" "$@"; }
mkdir -p "$BACKUP_DIR"

echo "[$(date '+%F %T')] 开始备份（实例 $PROJECT）..."

# 1. 数据库导出
compose exec -T db pg_restore --version >/dev/null 2>&1 || true
compose exec -T db sh -c 'pg_dump -U "${POSTGRES_USER:-hanpei}" "${POSTGRES_DB:-hanpei_erp}"' | gzip > "$BACKUP_DIR/db_$DATE.sql.gz"

# 2. 上传文件与配置
tar czf "$BACKUP_DIR/data_$DATE.tar.gz" data .env 2>/dev/null || tar czf "$BACKUP_DIR/data_$DATE.tar.gz" data

# 3. 保留最近 30 份
ls -1t "$BACKUP_DIR"/db_*.sql.gz 2>/dev/null | tail -n +31 | xargs -r rm -f
ls -1t "$BACKUP_DIR"/data_*.tar.gz 2>/dev/null | tail -n +31 | xargs -r rm -f

echo "[$(date '+%F %T')] 备份完成：$BACKUP_DIR"
