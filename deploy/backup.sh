#!/usr/bin/env bash
# Hanpei ERP 数据备份（可挂 cron：每天凌晨 2 点执行）
# crontab -e 添加：0 2 * * * bash /opt/hanpei-erp/deploy/backup.sh >> /var/log/hanpei-backup.log 2>&1
set -e
cd "$(dirname "$0")"

DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR=${BACKUP_DIR:-./backups}
mkdir -p "$BACKUP_DIR"

echo "[$(date '+%F %T')] 开始备份..."

# 1. 数据库导出
docker compose exec -T db pg_restore --version >/dev/null 2>&1 || true
docker compose exec -T db sh -c 'pg_dump -U "${POSTGRES_USER:-hanpei}" "${POSTGRES_DB:-hanpei_erp}"' | gzip > "$BACKUP_DIR/db_$DATE.sql.gz"

# 2. 上传文件与配置
tar czf "$BACKUP_DIR/data_$DATE.tar.gz" data .env 2>/dev/null || tar czf "$BACKUP_DIR/data_$DATE.tar.gz" data

# 3. 保留最近 30 份
ls -1t "$BACKUP_DIR"/db_*.sql.gz 2>/dev/null | tail -n +31 | xargs -r rm -f
ls -1t "$BACKUP_DIR"/data_*.tar.gz 2>/dev/null | tail -n +31 | xargs -r rm -f

echo "[$(date '+%F %T')] 备份完成：$BACKUP_DIR"
