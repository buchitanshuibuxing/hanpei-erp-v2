#!/usr/bin/env bash
# 用新版本源码包升级（保留 deploy/.env、data/、backups/）。
# 用法：sudo bash upgrade.sh <newerp_src.tar.gz>
# 硬约定：包校验失败或备份失败必须立即中止，绝不静默沿用旧代码。
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(cd .. && pwd)
PKG=${1:-}

if [ -z "$PKG" ] || [ ! -f "$PKG" ]; then
  echo "用法: sudo bash upgrade.sh <newerp_src.tar.gz>"
  exit 1
fi

echo "[1/5] 升级前自动备份..."
BACKUP_DIR=${BACKUP_DIR:-./backups} bash ./backup.sh

echo "[2/5] 校验源码包结构..."
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
tar -xzf "$PKG" -C "$TMP"
if [ ! -f "$TMP/backend/app/main.py" ] || [ ! -f "$TMP/deploy/install.sh" ]; then
  echo "源码包结构不正确（缺 backend/app/main.py 或 deploy/install.sh），已中止；现有代码未改动"
  exit 1
fi

echo "[3/5] 沿用现有 .env（端口、随机密码、密钥不变）..."
if [ -f ./.env ]; then
  cp ./.env "$TMP/deploy/.env"
  chmod 600 "$TMP/deploy/.env"
fi

echo "[4/5] 覆盖代码（不删除现有 data/ 与 backups/）..."
cp -a "$TMP"/. "$ROOT"/

echo "[5/5] 重建镜像、执行 Alembic 迁移、健康检查..."
cd "$ROOT/deploy"
export HTTP_PORT="${HTTP_PORT:-$(sed -n 's/^HTTP_PORT=//p' .env 2>/dev/null | head -1)}"
export HTTP_PORT="${HTTP_PORT:-80}"
export COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-hanpei-newerp}"
bash ./install.sh
