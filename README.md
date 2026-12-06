# 瀚沛汽配外贸 ERP（Hanpei ERP）

面向**汽车配件外贸公司**的一体化管理系统：**进销存完整闭环 + 外贸增强 + 获客采集 + 素材/价格记忆**。
以 OE 号为核心（无车型件概念），覆盖 询价 → 报价 → 订单 → 采购/库存 → 出运/单证 → 收款/利润 → 售后 全业务链，并内置客户门户、阿语报价单、角色数据隔离等外贸特色能力。

> 当前版本：**v2.2.0（2026-12-06）**（`scripts/run_all.py --all` 一键回归 36 套；**界面、原型设计语言与全部业务功能未改动**）· 详细规划见 [ERP系统规划方案.md](ERP系统规划方案.md) · 变更见 [CHANGELOG.md](CHANGELOG.md) 与第 8–10 节

---

## 1. 功能总览

| 模块 | 核心能力 |
|---|---|
| **工作台** | 业绩统计（近 30 天滚动口径）、待办与提醒（翻页）、本月目标、我的订单状态一览、新手引导（可关闭） |
| **快速查价** | OE 秒查（归一化匹配、忽略横杠空格）、输入即搜、报价片段、转完整报价 |
| **产品中心** | OE 归一化搜索、CRUD（部分更新安全）、Excel 批量导入、图片批量上传按文件名 OE 自动匹配、安全库存 |
| **CRM** | 客户/联系人/跟进、360° 时间线、线索池（渠道归因）、商机管道、客户交接、门户账号管理（开设/重置密码） |
| **询价导入** | Excel/粘贴 OE 匹配（三色结果）、PDF 询价单解析、图片 OCR（可插拔）、阿里询盘转线索 |
| **报价编辑** | 自动带价、**客户价格记忆（同客户自动带出上次报价）**、折扣审批、付款拆分、QT PDF、阿语 PDF、复制报价、转订单 |
| **销售订单** | 状态机自动流转、收款登记驱动状态、分批出运、订单变更留痕、取消管控、信用额度审批、PI 导出 |
| **采购** | 供应商、采购单、分批到货入库（移动加权成本）、付款审批流、**采购退货单**（出库 + 自动生成退款付款单）、补货建议 |
| **库存** | 多仓库、余额 + 流水（逐笔可追溯）、期初导入、调拨、报损/调账、**盘点单**（账面快照→实盘→自动盘盈盘亏调账 + 盘点表导出）、安全库存预警 |
| **出运跟单** | 看板单选切换 + 业务员筛选、批次推进（二次确认）、装柜计算/唛头/分箱明细、货代代收回款 |
| **单证** | PI / CI / PL 汇总与在线预览、国内装箱单 Excel 导入 → 客户版 PL PDF 自动生成、翻页 |
| **财务** | 付款单（采购/报销/退货退款三类 + 分级审批）、三方对账、利润核算（毛利/净利双口径）、提成（按人汇总/发放留痕）、退税台账、售后索赔 |
| **报表** | 销售/产品/渠道/利润四分析、业务员业绩排行（目标可配）、经营健康（流失预警/毛利 TOP-FLOP/补货建议）、**应收账龄分析（到期日起算，五档分桶）** |
| **系统管理** | 用户管理、系统参数、**品牌设置（名称/LOGO 可换）**、**角色权限（成本脱敏/数据隔离可视化配置）**、操作日志、通知中心、飞书推送、备份/封存 |
| **素材管理** | 水印模板、发帖记录（归因闭环）、图片批量上传 OE 匹配、素材库 API 对接（设计已交底） |
| **获客工具** | WhatsApp 工具箱、海关数据导入转线索、地图采集（Agent 驱动）、自动采集三件套、归因统计 |
| **客户门户** | `/portal` 客户自助查单/下载单据/对账/确认订单，JWT scope 隔离（进不了内部接口） |
| **命令面板** | `Ctrl+K` 全局搜索（OE/客户/订单/报价/线索分组直达） |
| **剪藏扩展** | `chrome-extension/` 浏览器剪藏（Facebook/WhatsApp 信息一键入线索） |
| **MCP 服务器** | `backend/mcp_server.py` stdio 协议，10 个工具（写白名单仅 save_leads） |
| **阿语 PDF** | RTL 排版 + 阿语连写字形整形 + 中/英/阿混排 + 电子签章 |
| **客户价格记忆** | 同客户同 OE 自动带出历史报价（归一化互认、跨客户不串价） |
| **角色权限与数据隔离** | 成本脱敏（see_cost）+ 数据归属隔离（see_all），`settings.role_permissions` 可配置即时生效 |

## 2. 技术栈

| 层 | 选型 |
|---|---|
| 后端 | FastAPI + SQLAlchemy 2.0 + Pydantic v2 |
| 数据库 | SQLite（开发零配置）/ PostgreSQL（生产 Docker） |
| 前端 | Vue 3 + Vite + vue-router + **纯 CSS（无组件库，完全还原原型设计语言）** |
| 文档/PDF | reportlab（QT/PI/PL/阿语 RTL）、openpyxl（导入导出）、arabic-reshaper + python-bidi（阿语字形）、pypdf（PDF 询价解析） |
| 迁移 | **Alembic**（`da3f582f6e48` 初始 + `b3feec4bff84` P2 + `1690c0a99921` P0 + `b8b9d0e5490d` 客户规则价，共 44 张业务表；生产 PostgreSQL 不再靠手工 ALTER） |
| 工程 | `backend/constraints.txt` 精确锁 37 个包 · GitHub Actions CI（Python 3.12/3.13）· ruff · 结构化访问日志 |
| 桌面端 | Electron（Windows NSIS 安装包已出） |
| 测试/走查 | Python stdlib urllib 端到端测试 + puppeteer-core（真人浏览器走查） |
| 部署 | 单端口（FastAPI 托管 `frontend/dist`）/ Docker 一键（deploy/） |

## 3. 快速开始

```bash
# ① 后端（默认 SQLite，零配置可跑）
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -c constraints.txt   # 锁定精确版本
python seed.py                                        # 初始化管理员 + 示例数据（可选）
python -m alembic upgrade head                        # 生产 PostgreSQL 前执行；SQLite 开发可省略
$env:DATABASE_URL = "sqlite:///./data/erp_fresh.db"   # 可省略（默认同值）
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8008

# ② 前端（构建产物由后端托管，单端口部署）
cd frontend
pnpm install --registry https://registry.npmmirror.com
pnpm build
```

访问 **http://127.0.0.1:8008**（前端构建后由 FastAPI 统一托管，无需单独起前端服务）。

| 账号 | 密码 | 说明 |
|---|---|---|
| `admin` | `admin123` | 管理员（全模块） |
| `walkuser` | `walk123` | 业务员（数据隔离/成本脱敏视角） |
| — | — | 客户门户：`http://127.0.0.1:8008/portal` |

> 注：开发机使用 **8008** 端口（避让 C-Lodop 打印插件占用的 8000）；生产 Docker 部署走 80/443 不受影响。

### 生产部署（Linux 一键）

```bash
cd deploy && sudo bash install.sh
# 与同机已有实例并存时（避免端口/容器名冲突）：
sudo HTTP_PORT=8081 COMPOSE_PROJECT_NAME=hanpei-newerp bash install.sh
```

脚本：检测/安装 Docker → 生成随机密钥与初始管理员密码（`.env` 权限 600）→ 多阶段构建前后端镜像 → 启动 PostgreSQL + 后端 + Nginx → 等待 `/api/health` 200 → 打印访问地址与随机密码；失败会打印容器日志并以非零退出。容器启动先执行 `alembic upgrade head`。**已在 PVE Ubuntu 22.04 VM 实测通过**（见第 8 节）。备份 `bash backup.sh`、恢复 `bash restore.sh <备份>`、升级 `bash upgrade.sh <源码包>`；API 文档位于 `/docs`、`/openapi.json`、`/redoc`。

## 4. 测试体系

### 一键回归（推荐）

```bash
python scripts/run_all.py             # 核心套件
python scripts/run_all.py --all       # 全部 36 套
python scripts/run_all.py --port 8019 # 换端口避免冲突
```

`run_all.py` 会创建临时 SQLite 库 → 写入种子数据 → 调用 `fixtures.py` 用业务 API 补齐前置数据（供应商 / 采购单 / 12 条订单 / 门户账号）→ 自动起停 uvicorn → 逐套执行并汇总 PASS/FAIL，失败时打印完整 stdout/stderr。**测试不再依赖任何预置 db 快照**，服务地址通过 `ERP_BASE_URL` 注入。

### 单套执行（`scripts/`，36 套，幂等可重跑）

```bash
# 单套（服务需已启动）
.venv\Scripts\python.exe ..\scripts\test_quote_flow.py
# 全量清单见 run_all.py --list；以下为历史 PowerShell 手工写法，仅供调试
foreach ($t in @("test_quote_flow","test_order_flow","test_purchase_flow","test_stock_import","test_crm_flow",
  "test_asset_flow","test_finance_flow","test_pl_flow","test_scope_flow","test_approval_flow","test_export_import",
  "test_loading_flow","test_growth_flow","test_mail_flow","test_seal_lang_flow","test_portal_flow","test_capture_flow",
  "test_autocollect_flow","test_collect_upgrade","test_ux_flow","test_p0_fixes","test_p1_fixes","test_p2_fixes",
  "test_agent_mcp_flow","test_arabic_pdf","test_stocktake_return","test_price_memory")) {
  python ..\scripts\$t.py   # 输出 "ALL OK" 即通过
}
```

覆盖：询报价/订单/采购/库存/CRM/财务/单证/装柜/数据隔离/审批/导入导出/获客/邮件/阿语 PDF/门户/MCP/盘点/采购退货/价格记忆等全部业务闭环。

### 真人走查（`frontend/`，puppeteer 真浏览器）

| 脚本 | 视角 | 断言 |
|---|---|---|
| `walkthrough.mjs` | 业务员全动线 | 22 项 |
| `walkthrough2.mjs` | 财务/跟单/客户门户三视角 | 25 项 |
| `walkthrough_pm.mjs` | 资深产品经理（文案/口径/一致性） | 15 项 |
| `walkthrough_qa.mjs` | 测试验收（历史 bug 逐条回归） | 11 项 |
| `walkthrough_ui.mjs` | UI 设计师（分页/固定高/满屏/看板） | 18 项 |
| `check_buttons.mjs` | 全站按钮巡检（16 菜单逐按钮真点） | 18 项 |

```bash
cd frontend && node walkthrough.mjs   # 需本机 Edge（puppeteer-core）
```

## 5. 文档索引

| 文档 | 内容 |
|---|---|
| [ERP系统规划方案.md](ERP系统规划方案.md) | 功能规划 v2.1（含附录 C 交付变更记录、附录 D UI 版式规范） |
| [核心数据结构设计.md](核心数据结构设计.md) | 数据结构 v2.1（全表定义 + 附录交付变更记录） |
| [素材库API开发指南（交底版）.md](素材库API开发指南（交底版）.md) | 交素材库开发团队的 API 验收性要求（OE 归一化/一 OE 多图/验收清单） |
| [素材系统API接口设计.md](素材系统API接口设计.md) | 素材系统 API 完整设计（资源模型/匹配/同步/安全） |
| 操作手册 | [操作手册.md](操作手册.md)（按功能 18 章 + FAQ + 状态机速查）；应用内 ❓ 帮助手册同源速查版 |
| [prototype/ERP页面原型.html](prototype/ERP页面原型.html) | 页面原型（UI 完全还原此设计语言） |

## 6. 项目结构

```
backend/
  app/api/        接口层（orders/quotations/purchase/stocktake/finance/… 共 21 个模块）
  app/models/     SQLAlchemy 2.0 模型
  app/core/       鉴权/权限（cost_masked/data_scoped）/OE 归一化
  app/services/   PDF 生成（QT/PI/PL/阿语）/通知/采集/识别
  mcp_server.py   MCP 服务器（stdio，10 工具）
frontend/
  src/views/      20+ 页面视图    src/components/  通用组件（Pager 等）
  src/styles.css  全局样式（UI 版式规范）  walkthrough*.mjs  真人走查脚本
scripts/          27 套端到端测试 + 数据整理脚本
chrome-extension/ 浏览器剪藏扩展
desktop/          Electron 桌面客户端（Windows 安装包已出）
deploy/           Docker 一键部署（install.sh / backup.sh / restore.sh / upgrade.sh）
prototype/        页面原型（静态 HTML）
output/           样张输出（报价单/装箱单/走查截图）
```

## 7. 已知边界（外部依赖项）

| 项 | 状态 |
|---|---|
| 真实密钥实测 | 邮箱 SMTP/IMAP、飞书 Webhook、Google Maps、OCR 等均已实现并留配置位，需真实密钥实测 |
| 素材库 API 联调 | 交底文档已交付，待素材库侧开发完成后对接（ERP 侧 P0 功能已就绪） |
| macOS 桌面构建 | Electron 壳需在 Mac 上构建签名（Windows 包已出） |
| Linux 生产部署 | ✅ 已在 PVE `10.10.20.150:8081` 实测通过：3 容器健康、随机密码登录与业务冒烟、PostgreSQL 44 张业务表 + `alembic_version`（head `b8b9d0e5490d`）、中文 422；`backup.sh → restore.sh` 恢复演练通过；与同机 v1.0.4 的 80/8008 实例并存互不干扰 |
| 中文文本维护纪律 | 中文文件仅允许编辑工具修改（曾发生 PowerShell 批量替换损坏事故，见 UI 规范 D.4） |
| 历史 lint 风格债 | `pyproject.toml` 的 per-file-ignores 显式列出上一代代码的 E741/E702/F841/F541 等风格问题；真实缺陷规则（E4/E7/E9/F821）一律不放宽，本轮已修 2 处 F821 |
| 前端残留依赖 | `frontend/package.json` 仍声明 `element-plus`，但源码为纯 CSS、实际未使用；后续连同 lock 一并清理 |

## 8. 工程加固记录（2026-12-05，从 hanpei-erp v1.0.4 反向移植）

**前提：本节所有改动都不涉及前端 UI。** 24 个 Vue 视图、`styles.css`、1,020 行页面原型、阿语 RTL 报价单、客户价格记忆、MCP、Electron 桌面端与剪藏扩展全部保持原样。

| 类别 | 加固内容 |
|---|---|
| 可运行性 | 修 `/api/health` 被 SPA 通配符抢先返回 404 的路由顺序 bug；新增 `/api/system/version`；桌面端默认端口 8080 → 8008；`.venv` 不再依赖失效的绝对路径运行时 |
| 可移植性 | 清除 73 处 `C:\harness\new-erp` 硬编码：测试/构建/走查脚本改为基于 `__file__` / `import.meta.url` 的项目根相对路径；38 个开发期一次性诊断脚本归档到 `backend/_devtools/`，不参与回归 |
| 依赖 | `requirements.txt` 补齐 `alembic` / `arabic-reshaper` / `python-bidi` / `pypdf` / `pillow`（此前代码有 import 但未声明）；新增 `constraints.txt` 锁 37 个精确版本，并在第二个干净 venv 实测 `-c` 安装通过 |
| 迁移 | 补全 `app/models/__init__.py`（原来只注册 14 个类，其余表靠 API import 副作用）；新增 Alembic `env.py` + `alembic.ini` + `script.py.mako` 与初始迁移 `da3f582f6e48`，空库实测 40 张业务表 |
| 日志与异常 | 结构化访问日志（不读 body）、中文 422、未捕获异常通用 500 且不回传异常类型/消息、启动/停止日志、催办失败不再静默吞掉 |
| 账号与密钥 | `SECRET_KEY` 不再硬编码可预测值（默认落盘随机生成到 `data/secret.key`）；`_ensure_admin()` 与 `seed.py` 读 `BOOTSTRAP_ADMIN` / `BOOTSTRAP_PASSWORD`；`install.sh` 生成随机初始密码并打印、`.env` 权限 600、老 `.env` 幂等补齐 |
| 工程基建 | `pyproject.toml`（ruff）、`.github/workflows/ci.yml`（Python 3.12/3.13 双矩阵：compileall → lint → 一键回归 → Alembic 空库断言 → 前端构建）、`scripts/run_all.py` + `fixtures.py` |
| 仓库卫生 | 补 `.gitignore`（`*.db`、`data/secret.key`、`desktop/release/`、`output/` 生成物）；上层仓库也已忽略 `new-erp/`，避免 `git add .` 把上一代目录（含 db / exe / node_modules）整包提交 |
| 真实缺陷 | 修复 `portal.py` 客户版 PL 缺 `company_info` 导入（原本必 500）、mini SMTP 夹具的 `msg` 未初始化；对照我方口径修掉「测试依赖预置数据」问题 |

### P0 加固（2026-12-06）：权限真正生效 + 并发热点

迁移 `1690c0a99921`（`users` 加 `failed_count` / `locked_until`），业务表仍 43 张；**前端 UI 仍未改动**。

| 项 | 实现 |
|---|---|
| 集中式鉴权 | 权限判定并入 `get_current_user` 依赖（复用本就存在的 User 查询，零额外 DB 开销；同步依赖由 FastAPI 放线程池）+ `core/permissions.py` 的路径→模块映射，**172 / 174 条路由**纳入模块×动作校验（未映射的正好是 login 与 /me） |
| 业务口径兼容 | 利润 / 提成 / 库存余额三张脱敏只读报表仍允许业务员查看（按 `cost_masked` 脱敏），不按 finance / inventory 写模块一刀切 |
| 门户隔离 | 门户令牌（`scope=portal`）被内部接口拒绝，内部令牌被 `portal_auth` 拒绝 |
| 灰度开关 | `AUTH_GUARD_DRY_RUN=<文件>` 只记录不拒绝，上线前可用真实回归流量核对矩阵 |
| 登录保护 | 连续失败 5 次锁账号 15 分钟（落库）；同一 IP 1 分钟内失败 10 次返回 429。**只统计失败**，成功登录不计数，不影响批量回归 |
| 报表优化 | `aging` 预加载 shipments 消除 N+1；`health` 补货改一次 `GROUP BY`；`sales/products/channels/health` 改列裁剪，不再构造全量 ORM 实体；`sales` 增加可选 `from_date` / `to_date` |

**实测对比**（2000 产品 / 1500 订单 / 3000 流水 / 2000 审计，SQLite、单 worker、20 并发）：

| 接口 | 优化前 | 优化后 |
|---|---:|---:|
| `/api/reports/aging` 单次 | 299 ms | 50 ms |
| `/api/reports/health` 单次 | 64 ms | 12 ms |
| `/api/reports/products` 单次 | 43 ms | 6 ms |
| `/api/reports/sales` 20 并发 | 1830 ms | **372 ms** |
| `/api/reports/aging` 20 并发 | 6484 ms | **2142 ms** |

> 实测教训：权限校验最初放在 `async` HTTP 中间件里同步查库，20 并发直接雪崩（报表 0/40 成功、60s 超时）。移到已有的 `get_current_user` 依赖后恢复且优于基线。**多 worker 经 1/2/4 worker 对照实测后明确暂缓**（低并发退化 2–4 倍、催办重复、权限缓存不一致）；`aging` 改走第 9 节的 SQL 化，PG 单 worker 20 并发 p95 降到 546ms。

新增 `scripts/test_p0_guards.py`：越权 403、门户双向隔离、登录失败锁定、6 个报表返回结构一致性；`run_all.py --all` 当时 **31/31 通过**（现为 33/33）。

### P2 业务护栏（2026-12-05 续）

以 Alembic 增量迁移 `b3feec4bff84` 落地，业务表 40 → 43；**前端 UI 仍未改动**。

| 护栏 | 实现 |
|---|---|
| 幂等键 | `idempotency_keys` + 中间件：写接口带 `Idempotency-Key` 只执行一次，重复返回首次响应；只缓存 JSON 响应，PDF / 文件流不受影响 |
| 编号 CAS | 7 个 `_next_*_no` 从 `count()+1` 改为 `sequences` 表 + 进程锁 + `version` CAS；启动时 `reconcile_sequences()` 按已有单据对齐，老库平滑切换 |
| 库存乐观锁 | `stock_balances.version` + `_add_stock` CAS 更新，并发覆盖返回 409 |
| 权限矩阵 | `core/permissions.py` 角色 × 模块 × 动作唯一事实源；`cost_masked` / `data_scoped` 从矩阵取值（保留 `settings.role_permissions` 覆盖）；新增 `require()` 供新接口使用，不替换既有 172 条路由鉴权 |
| 门户确认落库 | `portal_confirmations`（order_id + customer_id 唯一），重复确认累加 `confirm_count`，不改写订单状态 / 金额；内部只读 `/api/portal-confirmations` |
| 审计规范化 | `core/audit.py` 统一入口 + `audit_logs.module / actor_type / ip`；`services.notify.audit` 转发，49 处历史调用零改动 |

新增 `scripts/test_p2_guards.py` 六项边界回归（专用产品隔离，不污染其他套件）；`run_all.py --all` **30/30 通过**，核心套件 13/13。

### Docker 部署实测（2026-12-05，PVE VM 108）

- 环境：Ubuntu 22.04.5 / Docker 29.10 / Compose 5.8；隔离参数 `HTTP_PORT=8081`、`COMPOSE_PROJECT_NAME=hanpei-newerp`，代码目录 `/opt/hanpei-newerp`。
- 结果：3 容器健康；`/api/health`、SPA、登录（随机密码）、`/api/products`、`/api/orders` 全 200；PostgreSQL `public_tables=41`（40 业务表 + `alembic_version`），head `da3f582f6e48`；原有 80/8008 实例保持 200。P2 代码同步后重跑增量迁移，`public_tables=44`（43 业务表 + 版本表）、head `b3feec4bff84`，两个新护栏接口均 200；P0 同步后 head `1690c0a99921`。
- **实测抓到并修复 2 个本地/CI 都漏掉的问题**：阿里云 PyPI 未同步锁定的 `fastapi==0.165.2` → pip 报 `ResolutionImpossible`，改用清华 PyPI；Debian 官方 apt 装 `fonts-noto-cjk` 耗 285s，改用清华 trixie 源后全流程从 4m48s 降到 **31s**（apt 5.2s / pip 8.6s）。

验收命令：

```bash
python scripts/run_all.py --all     # 一键回归（自动起停服务 + 夹具）
python -m ruff check backend/app scripts
python -m compileall -q backend/app scripts
cd backend && python -m alembic upgrade head   # 空库应得 44 张业务表，head `b8b9d0e5490d`
cd frontend && npm run build
bash deploy/restore.sh <备份>   # 恢复前请先在测试实例演练
```

## 9. v2.1.0 收口（2026-12-06）：客户历史价 / 性能 / 工程治理

**主线定位**：面向汽配外贸批发商，以 **OE + 品牌**为核心，**不做车型适配 / 全量车型库**。界面版式仍未改动（仅报价明细表头币种改为随单据动态显示、单价单元格内增加历史价展开）。

| 类别 | 内容 |
|---|---|
| 客户历史价 | `/api/quotations/price-memory` 改单条 SQL（消除「客户超过 100 张报价就漏查」与 N+1），返回近 5 次含币种 / 汇率 / 单位 / 数量 / 单号 / 日期；新增 `/price-memory/batch` 一次补齐整张草稿；**同币种自动带价，跨币种只展示不自动套用**；`frontend/src/priceMemory.js` 统一承接「产品搜索加入行」与「草稿加载」（询价单导入 / 快速报价片段转入） |
| 报表 | SQL 化 `aging`（列裁剪 + 一次 `GROUP BY` 取出运日），返回结构逐字段一致；PG 单 worker 20 并发 p95 **1271 → 546 ms** |
| OE 匹配 | 一次载入 OE 索引 + 一次取产品快照 + 纯内存匹配，返回结构逐字段一致；2000 产品规模下万行全命中 **11.86 s → 37.8 ms**、万行全未命中 **10.24 s → 770 ms** |
| 工程治理 | `LICENSE`（Apache-2.0）、`SECURITY.md`、`CHANGELOG.md`、`.github/dependabot.yml`；CI 增加增量迁移断言、ruff 锁版本、回归改全量套件 |
| 运维闭环 | `deploy/restore.sh`（危险确认 + 自动回滚备份）、`deploy/upgrade.sh`（备份 → 包校验 → 保留 `.env` → 重建迁移），消除 `install.sh` 里升级提示的死链；Nginx 显式反代 `/docs` `/openapi.json` `/redoc`（此前被 SPA 兜底返回前端页面） |

**验收**：`run_all.py --all` 当时 **33/33**；ruff / compileall 全绿；Alembic 空库 43 张业务表、增量路径老用户补列默认值正确；新增 `scripts/test_price_memory_guards.py`（101 张报价 / 跨币种 / 批量 / 归一化 / 5 条上限）与 `scripts/test_oe_bulk.py`（5000 行 < 5s 闸门）。

**明确不做**：多 worker（实测低并发退化 2–4 倍、催办重复、权限进程内缓存不一致）、车型适配、多租户 / 微服务 / 工作流引擎 / 完整 i18n / 消息队列。

## 10. v2.2.0（2026-12-06）：客户规则价 / 单证模板 / 运维与一键安装

**本轮范围按用户确认：只完善客户规则价与单证模板配置化，加上运维与一键安装；车型适配明确不做。**
界面仍沿用既有版式与卡片样式（系统管理页新增规则价配置卡片与模板字段，报价页取价提示沿用原位置）。

| 类别 | 内容 |
|---|---|
| 客户规则价 | 新增 `price_rules` 表（迁移 `b8b9d0e5490d`）；按客户专属 / OE / 数量阶梯 / 币种 / 有效期 / 优先级匹配；报价取价 **规则价 > 客户历史价 > 产品标准价**，跨币种只展示不套用；`/api/price-rules` CRUD + resolve，纳入权限矩阵 |
| 单证模板 | 公司抬头补充地址/网址、报价单标题与副标题、默认付款条款、英文/阿语页脚、阿语默认条款、装箱单页脚全部进入系统参数；**默认配置下 PDF 输出与旧版逐字一致**，商业发票 / 门户 PI 的显式标题不受影响 |
| 运维 | `scripts/purge_old_data.py`（默认 dry-run，`--apply` 才删 4 类高频表）；催办循环加 **settings 表跨进程租约**（不新增表、不引入消息队列，多实例只跑一份）；15 个上传接口统一大小上限 20 MB + 扩展名白名单，单端口直跑也有保护 |
| 一键安装 | `install.sh` 增加环境预检（Compose 版本 / 磁盘 / 端口占用提示）与**业务冒烟**（登录 + 产品 + 规则价 + 系统参数）；修复 `backup.sh` 在 `COMPOSE_PROJECT_NAME` 隔离实例下连不到 db 的缺陷；`backup.sh / restore.sh / upgrade.sh` 项目名统一 |
| 回归 | `test_price_rules.py`、`test_doc_template.py`、`test_ops_guards.py`；`run_all.py --all` **36/36**；CI 断言 44 表 + head `b8b9d0e5490d` |

**仍不做**：车型适配 / 全量车型库（批发商只需 OE + 品牌）、HS 编码与报关要素、OE 替代件链、搜索 FTS、多 worker、多租户 / 微服务 / 工作流 / 完整 i18n / 消息队列。

---
*规划、数据结构、实现、测试四者一致 —— v2.1（2026-11-23）：进销存闭环补全（盘点单/采购退货单）+ 客户价格记忆；v2.1.0（2026-12-06）：客户历史价修正、OE 批量匹配与报表 SQL 化、工程治理收口。*
