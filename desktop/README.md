# Hanpei ERP 桌面客户端（Windows / macOS）

把 ERP 装进原生桌面窗口：开机即用、独立任务栏图标、内嵌浏览器全屏办公，不用开浏览器。

## 使用（开发模式）

```bash
cd desktop
pnpm install
pnpm start        # 启动桌面客户端
```

首次运行会弹出**服务器设置**：填公司 ERP 服务器地址（内网映射地址，如 `http://erp.hanpei.com:8008`），之后可在菜单「文件 → 服务器设置」随时修改。断线时页面有「重试」并可改地址。

## 打包安装包

| 平台 | 命令 | 产物 |
|---|---|---|
| Windows | `pnpm run dist:win` | `release/Hanpei ERP Setup 1.0.0.exe`（NSIS 安装器） |
| macOS | `pnpm run dist:mac`（需在 Mac 上执行） | `release/Hanpei ERP-1.0.0.dmg` |

> macOS 安装包必须在 macOS 系统上构建（electron-builder 限制）。Windows 上可直接出 Windows 安装器。

## 说明

- 客户端只是一层原生壳：**数据与服务端完全一致**，谁登录谁的权限（业务员照样受数据权限隔离）；
- 外部链接（如飞书跳转）自动用系统浏览器打开；
- 图标在 `assets/`（icon.png / icon.ico），可替换为公司 LOGO；
- 服务器地址保存在本机用户目录（`%APPDATA%/hanpei-erp-desktop/config.json`），不上传。
