FROM python:3.15-slim
# 国内镜像：实测 Debian 官方源装 fonts-noto-cjk 需 285s，清华 trixie 源可大幅缩短。
# deb822 格式（Debian 12+）路径为 /etc/apt/sources.list.d/debian.sources。
RUN sed -i \
      -e 's|http://deb.debian.org/debian-security|https://mirrors.tuna.tsinghua.edu.cn/debian-security|g' \
      -e 's|http://deb.debian.org/debian|https://mirrors.tuna.tsinghua.edu.cn/debian|g' \
      /etc/apt/sources.list.d/debian.sources 2>/dev/null || true
RUN DEBIAN_FRONTEND=noninteractive apt-get update -qq \
    && apt-get install -y -qq --no-install-recommends fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/requirements.txt backend/constraints.txt ./
# 阿里云 PyPI 未同步 fastapi==0.165.2 等锁定版本，会报 ResolutionImpossible；统一走清华。
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple/ -r requirements.txt -c constraints.txt
COPY backend/ .
EXPOSE 8000
CMD ["sh", "-c", "python -m alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
