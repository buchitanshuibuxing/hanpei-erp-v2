# 瀚沛汽配 ERP × 素材系统 API 接口设计建议 v1.0

> 目标：素材系统作为独立服务承载全部商品/营销素材；ERP 产品中心按 **OE 号**从此 API 匹配产品图片并同步。
> 设计原则：OE 驱动（与 ERP 一致，无车型件概念）、归一化一致、增量同步、失败可降级。

---

## 1. 总体架构与角色

```
┌──────────────┐   匹配/拉取（产品中心同步图）   ┌──────────────┐
│  瀚沛 ERP     │ ────────────────────────────▶ │  素材系统 API  │
│  (消费/生产)  │ ◀──────────────────────────── │  (素材中心)    │
└──────────────┘   Webhook 推送（新素材/新标签） └──────────────┘
        ▲                    ▲
   剪藏扩展/采集Agent    人工上传/设计产出（生产方）
```

- **素材系统**：素材的存储、打标（OE/产品编码/标签/来源/版权）、检索、交付（CDN）。
- **ERP**：消费方（产品中心匹配图片）+ 生产方（采集入库的图回传素材库）。
- 双向都做，但**匹配消费是第一优先级**。

## 2. 通用约定（必须双方一致）

| 约定 | 规范 |
|---|---|
| **OE 归一化** | `normalize_oe`：去空格/连字符/下划线，转大写（例：`25100-03011` → `2510003011`）。**API 所有 OE 匹配一律按 oe_norm 进行**，同时返回 `oe_raw` |
| 认证 | `X-API-Key: <key>`（每环境一把：prod/test）；Webhook 用 `X-Signature: HMAC-SHA256(body, secret)` |
| 版本 | 路径前缀 `/v1`；只增字段不删改；破坏性变更走 `/v2` |
| 分页 | cursor 分页：`?limit=50&cursor=xxx` → `{items, next_cursor}`；limit ≤ 200 |
| 幂等 | 所有 POST 支持 `Idempotency-Key` 头（防重试重复创建） |
| 限流 | 默认 120 req/min/key，超限 429 + `Retry-After` |
| 错误体 | `{"error": {"code": "OE_NOT_FOUND", "message": "...", "request_id": "..."}}`，HTTP 状态码语义化 |
| 时间 | ISO 8601 UTC（`2026-11-21T07:21:00Z`） |

## 3. 资源模型

### 3.1 Asset（素材）

```json
{
  "id": "ast_8f3k2j",
  "type": "image",                  // image | video | doc
  "filename": "25100-03011_主图.jpg",
  "url": "https://cdn.example.com/a/ast_8f3k2j.jpg",
  "thumb_url": "https://cdn.example.com/a/ast_8f3k2j_400.webp",
  "width": 2000, "height": 2000, "size": 483920, "format": "jpg",
  "sha256": "9c2a...",              // 去重键
  "source": "photography",          // photography | official | scrape | clipper | customer
  "license": "self",                // self | supplier | web | unknown（版权合规用）
  "is_primary": true,               // 在所属 OE 下是否主图
  "role": "main",                   // main | detail | packaging | label | scene（缺省 detail）
  "oes": [
    { "oe_raw": "25100-03011", "oe_norm": "2510003011" }
  ],
  "product_codes": ["HP-0001"],     // 素材侧可选的产品编码（ERP 同步时互认）
  "tags": ["水泵", "主图", "白底"],
  "status": "available",            // available | archived
  "created_at": "2026-11-21T07:00:00Z",
  "updated_at": "2026-11-21T07:00:00Z"
}
```

### 3.2 辅助资源

- **Tag**：标签字典（`GET /v1/tags`），保证打标一致；
- **Album**：活动/专题合集（如"广交会 2026 样品图"）；
- **MatchResult**（3.3，只读派生结构）。

## 4. 核心端点设计

### 4.1 匹配类（产品中心同步图片的主链路）⭐

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/assets/match?oe=25100-03011&limit=10` | 单 OE 匹配。按优先级返回图片列表 |
| `POST` | `/v1/assets/match-batch` | **批量匹配（产品中心同步首选）**，一次请求匹配整批产品 |
| `GET` | `/v1/assets/by-product/{product_code}` | 按 ERP 产品编码直取（素材库已建档时最快） |

**POST /v1/assets/match-batch** 请求：

```json
{
  "items": [
    { "key": "oe",     "value": "25100-03011" },
    { "key": "oe",     "value": "22441 03050" },
    { "key": "product_code", "value": "HP-0001" }
  ],
  "limit_per_item": 6,
  "thumb_width": 400
}
```

响应：

```json
{
  "results": [
    {
      "key": "oe", "value": "25100-03011", "oe_norm": "2510003011",
      "matched": true,
      "assets": [
        { "id": "ast_8f3k2j", "url": "...", "thumb_url": "...", "is_primary": true,
          "width": 2000, "height": 2000, "source": "photography", "license": "self" }
      ]
    },
    { "key": "oe", "value": "22441 03050", "oe_norm": "2244103050", "matched": false, "assets": [] }
  ]
}
```

**匹配优先级（服务端排序，消费方照单全收）**：
1. `role` 优先：main > detail > packaging > label > scene；
2. `oe_norm` 精确命中；
3. 同 OE 下 `is_primary=true`；
4. source 优先级：photography > official > clipper > scrape > customer；
5. 分辨率/体积质量分降序；
6. 更新时间新者优先；
7. **tie-breaker：`id` 升序**（保证两次请求顺序完全一致，产品图不乱跳）。

**匹配策略说明**：素材库只做**精确 OE 归一化匹配**，不做模糊/车型推断（与 ERP"无车型件"原则一致）。

### 4.1.1 一 OE 多图策略（重要）

素材库同一 OE 会挂很多照片（源文件名不同、靠 OE 标签关联），搜一个 OE 返回全部照片。约定：

| 约定 | 说明 |
|---|---|
| Asset 增加 **`role`** 字段 | 枚举：`main`（主图）/ `detail`（细节）/ `packaging`（包装）/ `label`（标签面）/ `scene`（场景）；缺省 `detail`。无 role 时代际以 `is_primary` 兜底 |
| match 响应增加 **`total_matched`** | 该 OE 全部命中数（不受 limit_per_item 截断影响），消费方显示"共 N 张 / 已选 M 张" |
| 过滤参数 **`roles`** | `?roles=main,detail` 只取所需角色，省流量 |
| ERP 消费策略 | 默认导入 **1 主图 + 前 5 张细节图**（limit_per_item=6）；产品详情可浏览全部并手动换主图；报价单/PI 只用主图 |
| 重复图 | `sha256` 防完全重复；同角度近似重复由 P2 的 pHash 相似去重处理，短期靠 role/主图标记 + 人工挑 |

### 4.2 素材 CRUD 与检索

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/v1/assets` | 检索：`?oe=`, `?product_code=`, `?tag=`, `?source=`, `?q=`(文件名/标签), `?updated_since=`(增量), `?cursor=&limit=` |
| `GET` | `/v1/assets/{id}` | 详情 |
| `POST` | `/v1/assets` | 上传（multipart）或 `{"import_url": "..."}` 网络图导入 |
| `PATCH` | `/v1/assets/{id}` | 改 tags/source/license/is_primary/status |
| `DELETE` | `/v1/assets/{id}` | 归档（软删，不可恢复性操作另设 purge） |
| `POST` | `/v1/assets/{id}/oes` | 追加 OE 标签 `{"oes": ["25100-03011"]}` |
| `DELETE` | `/v1/assets/{id}/oes/{oe_norm}` | 解绑 OE |
| `POST` | `/v1/assets/{id}/primary` | 设为某 OE 下主图 `{"oe_norm": "..."}` |

### 4.3 同步机制（ERP 侧保持近实时）

**双轨制**：Webhook 推送为主 + 定时增量拉取兜底。

| 方法 | 路径 | 说明 |
|---|---|---|
| `POST` | `/v1/webhooks` | 订阅：`{"url": "https://erp.example.com/api/asset/sync-hook", "events": ["asset.created","asset.updated","asset.oe_added","asset.archived"]}` |
| `GET` | `/v1/events?since=` | 兜底拉取事件流（cursor 分页，保留 30 天） |

Webhook 体：

```json
{
  "event": "asset.oe_added",
  "at": "2026-11-21T07:21:00Z",
  "asset": { "id": "ast_8f3k2j", "oes": [{"oe_norm": "2510003011"}], "is_primary": true, "thumb_url": "...", "url": "..." }
}
```

- 重试：指数退避 5 次（1m/5m/30m/2h/6h），消费方按 `event.id` 幂等；
- ERP 消费端：`POST /api/asset/sync-hook`（校验签名 → 按 oe_norm 找产品 → 写 product_images 镜像）。

### 4.4 图片交付

- CDN 直链 + 变换参数：`?w=400&f=webp`（缩略图/列表图/原图三档：400 / 1200 / 原始）；
- 可选防盗链：临时签名 URL（`?exp=&sig=`，默认 2 小时）；
- 下载接口备用：`GET /v1/assets/{id}/download`（带 `Content-Disposition`）。

## 5. ERP 侧对接设计（产品中心"从素材库匹配"）

### 5.1 交互

```
产品中心 → [🔄 从素材库匹配图片] → 后端批量 match-batch（按本页产品 OE/编码）
        → 预览网格（命中图打勾，默认全选主图）→ [导入选中] → 写入 product_images
        → 未命中产品显示"素材库暂无图"（可一键去上传/采集）
```

### 5.2 数据落库（镜像 + 出处）

`product_images` 增量字段：`source`（local | asset_api）、`asset_id`、`asset_url`、`synced_at`。
- 镜像本地一份（防素材库不可用时产品页开天窗）；
- `asset_id` 去重：同素材不重复入库；
- 图片匹配逻辑与现有"文件名 OE 匹配"共用 `normalize_oe`，一套规则。

### 5.3 同步策略

| 场景 | 策略 |
|---|---|
| 人工同步 | 产品中心按钮（上述交互），显式确认导入 |
| 自动同步 | Webhook 命中已建产品 → 自动补图（记 audit）；无产品 → 进"待关联"队列 |
| 定时兜底 | 每晚 `GET /v1/assets?updated_since=上次水位` 拉增量 |
| 失败降级 | 素材库不可达 → 用本地镜像图，标"离线缓存"；下轮同步补齐 |

### 5.4 配置（系统管理新增"素材库对接"卡）

`asset_api_base` / `asset_api_key` / `asset_webhook_secret` / `asset_auto_sync`（开关）/ 水位时间戳。

## 6. 安全与合规

1. API Key 分环境、可吊销、最小权限（只读 key / 读写 key 分开给）；
2. Webhook HMAC 签名 + 时间戳防重放（±5 分钟）；
3. **版权字段必填**（license/source）：产品中心只自动同步 `license ∈ (self, supplier)` 的图，`web/unknown` 需人工确认（防侵权）；
4. 审计：ERP 侧同步写 audit（"素材库同步"，含 asset_id 列表）。

## 7. 错误码表

| code | HTTP | 含义 |
|---|---|---|
| `OE_NOT_FOUND` | 404 | 该 OE 无素材 |
| `INVALID_OE` | 400 | OE 格式无法归一化 |
| `DUPLICATE_ASSET` | 409 | sha256 已存在（返回已存在 id） |
| `RATE_LIMITED` | 429 | 超限，见 Retry-After |
| `WEBHOOK_SIGNATURE_INVALID` | 401 | 签名校验失败 |

## 8. 演进路线（建议三期）

| 期 | 交付 | 对应 ERP 动作 |
|---|---|---|
| **P0** | 资源模型 + CRUD + `match`/`match-batch` + CDN | 产品中心"从素材库匹配"按钮 + product_images 镜像 |
| **P1** | Webhook + events 增量 + 签名 URL + 版权字段 | sync-hook 端点 + 自动补图 + 系统管理对接卡 |
| **P2** | 相似图/去重增强（pHash）、视频素材、批量打标（OE Excel） | 报价单/PI 配图、发帖记录关联素材 |

## 9. 最小可用验收清单（P0）

- [ ] `POST /v1/assets/match-batch` 50 个 OE < 500ms 返回；
- [ ] 归一化互认：`25100-03011`/`25100 03011`/`2510003011` 三种写法命中同一素材；
- [ ] **一 OE 多图**：单 OE 挂 50 张时返回 `total_matched=50`、按 role/主图稳定排序、limit_per_item 截断正确；
- [ ] 排序稳定：同一请求参数两次调用顺序完全一致（tie-breaker 生效）；
- [ ] 主图 + 至少 2 张细节图排序稳定；
- [ ] 未命中返回结构稳定（matched:false 而非 404 整体报错）；
- [ ] 幂等重试不产生重复素材；
- [ ] ERP 侧一次导入 100 产品图片成功且 audit 可查。

---
*本设计与《ERP系统规划方案》附录 D（UI 规范）、第 3.8 节（图片 OE 匹配）同源：归一化函数、审计与降级策略保持一致。*
