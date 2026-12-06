# 构建阶段：npm 镜像走国内源，构建产物交给 nginx
FROM node:25-alpine AS build
WORKDIR /web
RUN npm config set registry https://registry.npmmirror.com
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN npm install -g pnpm@9 && pnpm install --frozen-lockfile || pnpm install
COPY frontend/ .
RUN pnpm build

FROM nginx:alpine
COPY --from=build /web/dist /usr/share/nginx/html
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
