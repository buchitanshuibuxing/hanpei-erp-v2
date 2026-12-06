#!/usr/bin/env bash
# ============================================================
# Hanpei ERP 一键安装脚本（Linux，Docker Compose）
# 用法：sudo bash install.sh
# 加固点（从 hanpei-erp v1.0.4 移植）：
#   - 随机初始管理员密码并真正生效（BOOTSTRAP_* 传入容器）
#   - 老 .env 幂等补齐缺失键，避免 ${...:?} 拒绝启动
#   - 健康检查用实际 HTTP_PORT，失败打印日志并以非零退出
#   - .env 权限 600，不再打印/硬编码 admin123
#   - HTTP_PORT / COMPOSE_PROJECT_NAME 可覆盖，便于与同机已有实例并存
# 用法：
#   sudo bash install.sh
#   sudo HTTP_PORT=8081 COMPOSE_PROJECT_NAME=hanpei-newerp bash install.sh
# ============================================================
set -e
set -o pipefail

rand() { head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n' | cut -c1-"${1:-24}"; }

PROJECT_NAME="${COMPOSE_PROJECT_NAME:-hanpei-erp}"
DESIRED_PORT="${HTTP_PORT:-80}"
compose() { docker compose -p "$PROJECT_NAME" "$@"; }

echo "=============================================="
echo "  Hanpei ERP 汽配外贸管理系统 · 一键安装"
echo "  实例：$PROJECT_NAME   端口：$DESIRED_PORT"
echo "=============================================="

# 1. 权限与系统检测
if [ "$(id -u)" != "0" ]; then
  echo "请用 root 运行：sudo bash install.sh"
  exit 1
fi
if [ -f /etc/os-release ]; then . /etc/os-release; OS=$ID; else OS=unknown; fi
echo "[1/6] 检测系统：$OS $(uname -m)"

# 2. 安装 Docker（已装则跳过；使用国内源）
if ! command -v docker >/dev/null 2>&1; then
  echo "[2/6] 未检测到 Docker，开始安装（阿里云镜像源）..."
  if [ "$OS" = "ubuntu" ] || [ "$OS" = "debian" ]; then
    apt-get update -qq && apt-get install -y -qq ca-certificates curl gnupg
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://mirrors.aliyun.com/docker-ce/linux/$OS/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://mirrors.aliyun.com/docker-ce/linux/$OS $(. /etc/os-release && echo $VERSION_CODENAME) stable" > /etc/apt/sources.list.d/docker.list
    apt-get update -qq && apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-compose-plugin
  elif [ "$OS" = "centos" ] || [ "$OS" = "rocky" ] || [ "$OS" = "almalinux" ]; then
    yum install -y -q yum-utils
    yum-config-manager --add-repo https://mirrors.aliyun.com/docker-ce/linux/centos/docker-ce.repo
    yum install -y -q docker-ce docker-ce-cli containerd.io docker-compose-plugin
  else
    echo "未识别的发行版，请先手动安装 Docker 后重跑本脚本"
    exit 1
  fi
  systemctl enable --now docker
else
  echo "[2/6] Docker 已安装：$(docker --version)"
fi

# 3. 生成 / 补齐配置（幂等）
cd "$(dirname "$0")"
if [ ! -f .env ]; then
  echo "[3/6] 生成 .env 配置（随机数据库密码、密钥与管理员密码）..."
  cat > .env <<EOF
POSTGRES_USER=hanpei
POSTGRES_PASSWORD=$(rand 32)
POSTGRES_DB=hanpei_erp
SECRET_KEY=$(rand 48)
BOOTSTRAP_ADMIN=admin
BOOTSTRAP_PASSWORD=$(rand 12)
HTTP_PORT=$DESIRED_PORT
CORS_ORIGINS=*
EOF
else
  echo "[3/6] 检测到已有 .env，沿用并补齐缺失键"
  grep -q '^BOOTSTRAP_ADMIN=' .env     || echo "BOOTSTRAP_ADMIN=admin" >> .env
  grep -q '^BOOTSTRAP_PASSWORD=' .env  || echo "BOOTSTRAP_PASSWORD=$(rand 12)" >> .env
  grep -q '^SECRET_KEY=' .env          || echo "SECRET_KEY=$(rand 48)" >> .env
  grep -q '^HTTP_PORT=' .env           || echo "HTTP_PORT=$DESIRED_PORT" >> .env
fi
chmod 600 .env

# 4. 构建并启动
echo "[4/6] 构建镜像并启动服务（首次约 5-10 分钟）..."
compose build
compose up -d

# 5. 等待服务就绪（health 必须在 SPA 通配符之前注册才有效）
PORT=$(sed -n 's/^HTTP_PORT=//p' .env | head -1)
PORT=${PORT:-80}
HEALTH="http://127.0.0.1:${PORT}/api/health"
echo "[5/6] 等待服务就绪：$HEALTH"
ready=0
for i in $(seq 1 60); do
  if curl -fsS --max-time 3 "$HEALTH" >/dev/null 2>&1; then ready=1; break; fi
  sleep 2
done
if [ "$ready" -ne 1 ]; then
  echo "健康检查失败：$HEALTH"
  echo "---- 最近日志 ----"
  compose logs --tail=80 backend web || true
  exit 1
fi
echo "  服务已就绪（health 200）"

# 6. 完成提示
IP=$(hostname -I 2>/dev/null | awk '{print $1}')
ADMIN_USER=$(sed -n 's/^BOOTSTRAP_ADMIN=//p' .env | head -1)
ADMIN_PASS=$(sed -n 's/^BOOTSTRAP_PASSWORD=//p' .env | head -1)
echo "[6/6] 安装完成！"
echo "=============================================="
echo "  访问地址：http://${IP:-本机IP}:${PORT}"
echo "  初始账号：${ADMIN_USER:-admin} / $ADMIN_PASS"
echo "            （随机生成，见 .env；请登录后立即修改密码）"
echo ""
echo "  常用命令（在本目录执行）："
echo "    启动：docker compose up -d"
echo "    停止：docker compose down"
echo "    日志：docker compose logs -f"
echo "    备份：bash backup.sh"
echo "    恢复：bash restore.sh <备份文件>    升级：bash upgrade.sh <源码包>"
echo "=============================================="
