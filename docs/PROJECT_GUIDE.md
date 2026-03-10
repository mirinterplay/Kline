# Kline 项目说明文档
## 目录导航

- [快速入口：5分钟跑通](#quickstart)
- [快速入口：故障速查](#troubleshooting)
- [项目概述](#overview)
- [分层架构说明](#architecture)
- [API 说明](#api)
- [数据源模式](#providers)
- [错误处理与排错](#debugging)
- [今日对话补充](#daily-notes)


<a id="quickstart"></a>
## 快速入口：5分钟跑通 Checklist

按下面顺序执行，可最快验证服务全链路可用。

### 16.1 环境与依赖

```bash
cd /home/paperminer/Kline
conda activate Kine_miner
pip install -r requirements.txt
```

### 16.2 配置 `.env`

```bash
cp .env.example .env
```

最小必填（先用 demo 跑通）：

```env
DATA_PROVIDER=demo
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=你的用户
MYSQL_PASSWORD=你的密码
MYSQL_DB=kline
```

如果要走 jvquant，再补：

```env
DATA_PROVIDER=jvquant
JVQUANT_TOKEN=你的token
JVQUANT_CATE=stock
JVQUANT_FQ=不复权
```

### 16.3 初始化数据库

```sql
CREATE DATABASE IF NOT EXISTS kline CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

```bash
python scripts/create_tables.py
```

### 16.4 启动服务

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 16.5 健康检查

```bash
curl "http://127.0.0.1:8000/api/v1/health"
```

返回 `status=ok` 说明服务正常。

### 16.6 同步并查询（必须先同步再查询）

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/klines/sync" \
  -H "Content-Type: application/json" \
  -d '{
    "symbol":"600519",
    "timeframe":"1d",
    "start":"2026-02-01T00:00:00Z",
    "end":"2026-03-10T23:59:59Z"
  }'
```

```bash
curl "http://127.0.0.1:8000/api/v1/klines?symbol=600519&timeframe=1d&start=2026-02-01T00:00:00Z&end=2026-03-10T23:59:59Z&limit=50"
```

### 16.7 VSCode 运行注意事项

1. 优先使用模块方式运行：

```bash
python -m app.infrastructure.providers.jvquant_provider
```

2. 若直接运行文件，需保证 `PYTHONPATH=/home/paperminer/Kline`。

### 16.8 一键自检（可选）

```bash
python -m compileall app scripts
```


<a id="troubleshooting"></a>
## 快速入口：故障速查表（1页）

| 现象 | 可能原因 | 快速检查 | 处理方式 |
|---|---|---|---|
| `ModuleNotFoundError: No module named 'app'` | 直接按文件路径运行，包根路径未加入 | `pwd` 是否在 `/home/paperminer/Kline` | 用 `python -m app.xxx` 运行，或设置 `PYTHONPATH=/home/paperminer/Kline` |
| `GET /api/v1/klines` 返回 `[]` | 未先同步；时间窗口不匹配；symbol/timeframe 不一致 | 先看 `POST /klines/sync` 的 `fetched/upserted` | 先同步再查询；查询参数用完整 ISO 时间（含 `Z`） |
| `fetched=0` | 上游未返回数据（token/网络/DNS） | 跑 `python scripts/jvquant_probe.py` | 检查 `JVQUANT_TOKEN`、网络、DNS；确认 `DATA_PROVIDER=jvquant` |
| `JVQUANT_TOKEN is required` | 未配置 token | `grep JVQUANT_TOKEN .env` | 在 `.env` 设置 `JVQUANT_TOKEN=...` |
| MySQL 连接失败 | host/port/user/password/db 错误，或服务未启动 | `mysql -h 127.0.0.1 -P 3306 -u 用户 -p` | 修正 `.env` 的 `MYSQL_*`，确认数据库服务在线 |
| 启动时报 `No module named sqlalchemy` | 当前解释器没装依赖 | `python -c "import sqlalchemy"` | `conda activate Kine_miner && pip install -r requirements.txt` |
| 建表失败 | 数据库不存在或权限不足 | 手动执行 `CREATE DATABASE ...` | 给用户授权：`GRANT ALL PRIVILEGES ON kline.* ...` |
| jvquant 返回空字典 `{}` | 未分配到业务服务器（常见网络问题） | 终端日志是否有 `请求数据库服务器地址失败` | 优先排查网络连通、DNS、代理 |
| VSCode 运行和终端表现不一致 | 解释器或工作目录不一致 | 看 VSCode 右下角解释器、`cwd` | 固定解释器为 `Kine_miner`，并使用 `.vscode/launch.json` |

### 17.1 三条最小诊断命令

```bash
# 1) 健康检查
curl "http://127.0.0.1:8000/api/v1/health"

# 2) 先同步
curl -X POST "http://127.0.0.1:8000/api/v1/klines/sync" \
  -H "Content-Type: application/json" \
  -d '{"symbol":"600519","timeframe":"1d","start":"2026-02-01T00:00:00Z","end":"2026-03-10T23:59:59Z"}'

# 3) 再查询
curl "http://127.0.0.1:8000/api/v1/klines?symbol=600519&timeframe=1d&start=2026-02-01T00:00:00Z&end=2026-03-10T23:59:59Z&limit=50"
```
<a id="overview"></a>
## 1. 项目概述

这是一个用于股票 K 线数据采集、入库、查询服务与后续分析扩展的工程化骨架项目。

当前版本重点：

1. 提供 `FastAPI + MySQL` 的可运行后端服务。
2. 提供可切换的数据源（`demo` / `jvquant`）。
3. 完成 K 线幂等入库（upsert）与查询接口。
4. 使用分层架构训练面向对象设计与可扩展能力。

## 2. 功能边界（当前）

已实现：

1. 健康检查接口。
2. 通过 API 触发 K 线同步。
3. 查询指定标的、周期、时间范围的 K 线。
4. MySQL 自动建表与唯一键约束。
5. jvQuant `kline(code, cate, fq, type, limit)` 调用接入。

未实现（后续建议）：

1. 定时任务调度（增量更新、补缺）。
2. 指标计算与策略回测模块。
3. 完整单元测试与集成测试。
4. 生产级鉴权、限流、监控告警。

## 3. 技术栈

1. Python 3.10+
2. FastAPI
3. SQLAlchemy 2.0
4. MySQL（`pymysql` 驱动）
5. Pydantic Settings
6. jvQuant（可选数据源）

依赖文件：`/home/paperminer/Kline/requirements.txt`

## 4. 目录结构

```text
/home/paperminer/Kline
├─ app/
│  ├─ main.py
│  ├─ core/
│  ├─ domain/
│  ├─ application/
│  ├─ infrastructure/
│  └─ interface/
├─ docs/
│  └─ PROJECT_GUIDE.md
├─ scripts/
│  ├─ create_tables.py
│  ├─ demo_sync.py
│  └─ jvquant_probe.py
├─ src/
│  └─ queryBusinessServer.py
├─ tests/
├─ .env.example
└─ README.md
```

<a id="architecture"></a>
## 5. 分层架构说明

### 5.1 Domain（领域层）

职责：定义业务对象和抽象接口，不依赖具体框架与存储。

1. `KLine`：核心领域实体，包含 OHLCV 字段与业务校验。
2. `MarketDataProvider`：行情数据提供者抽象。
3. `KLineRepository`：K 线仓储抽象。

### 5.2 Application（应用层）

职责：编排用例流程。

1. `SyncService`：调用 Provider 拉取数据，做标准化校验后入库。
2. `QueryService`：调用 Repository 执行查询。

### 5.3 Infrastructure（基础设施层）

职责：对接外部系统与技术实现。

1. SQLAlchemy 表模型与数据库会话。
2. `MySQLKLineRepository`：MySQL 版仓储实现。
3. `DemoMarketDataProvider`：本地模拟数据。
4. `JvQuantProvider`：jvQuant 实际拉取实现（含响应兼容解析）。

### 5.4 Interface（接口层）

职责：HTTP 路由、请求响应模型、依赖注入。

1. `kline` 路由：同步与查询接口。
2. `health` 路由：服务健康检查。
3. `dependencies`：按配置切换 provider。

## 6. 数据模型设计

### 6.1 表：`instruments`

字段（关键）：

1. `symbol`、`market`（唯一约束）
2. `name`、`asset_type`、`active`

### 6.2 表：`klines`

字段（关键）：

1. 维度：`symbol`、`market`、`timeframe`、`ts`
2. 指标：`open`、`high`、`low`、`close`、`volume`、`amount`
3. 元数据：`source`

约束与索引：

1. 唯一键：`(symbol, timeframe, ts)`
2. 索引：`(symbol, timeframe, ts)`

幂等策略：

1. 入库使用 `ON DUPLICATE KEY UPDATE`。
2. 同一 `symbol + timeframe + ts` 重复同步会更新而非重复插入。

## 7. 配置说明（.env）

模板文件：`/home/paperminer/Kline/.env.example`

核心配置：

1. `APP_NAME`：服务名称。
2. `APP_ENV`：环境标识（`dev` / `prod` 等）。
3. `APP_HOST`、`APP_PORT`：服务监听地址与端口。
4. `DATA_PROVIDER`：数据源，`demo` 或 `jvquant`。
5. `MYSQL_*`：数据库连接参数。
6. `JVQUANT_TOKEN`：jvQuant 授权 token（使用 jvquant 数据源时必填）。
7. `JVQUANT_CATE`：证券品种（`stock` / `bond` / `etf` / `index`）。
8. `JVQUANT_FQ`：复权类型（`前复权` / `后复权` / `不复权`）。
9. `JVQUANT_LOG_LEVEL`：日志级别数值（例如 `20`）。

## 8. 快速启动

### 8.1 安装与初始化

```bash
cd /home/paperminer/Kline
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### 8.2 创建数据库

```sql
CREATE DATABASE IF NOT EXISTS kline CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 8.3 建表

```bash
python scripts/create_tables.py
```

### 8.4 启动服务

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

访问：

1. OpenAPI：`http://127.0.0.1:8000/docs`
2. 健康检查：`http://127.0.0.1:8000/api/v1/health`

<a id="api"></a>
## 9. API 说明

基础前缀：`/api/v1`

### 9.1 健康检查

1. 方法：`GET`
2. 路径：`/health`
3. 响应示例：

```json
{
  "status": "ok",
  "ts": "2026-03-10T13:00:00+00:00"
}
```

### 9.2 同步 K 线

1. 方法：`POST`
2. 路径：`/klines/sync`
3. 请求示例：

```json
{
  "symbol": "600519",
  "timeframe": "1d",
  "start": "2026-02-01T00:00:00Z",
  "end": "2026-03-01T00:00:00Z"
}
```

4. 响应示例：

```json
{
  "symbol": "600519",
  "timeframe": "1d",
  "fetched": 20,
  "upserted": 20
}
```

### 9.3 查询 K 线

1. 方法：`GET`
2. 路径：`/klines`
3. 参数：
   `symbol`（必填）、`timeframe`、`start`、`end`、`limit`

示例：

```bash
curl "http://127.0.0.1:8000/api/v1/klines?symbol=600519&timeframe=1d&limit=50"
```

<a id="providers"></a>
## 10. 数据源模式

### 10.1 demo 模式

用途：联调 API、数据库、服务流程，不依赖外部网络。

设置：

```env
DATA_PROVIDER=demo
```

可使用脚本：

```bash
python scripts/demo_sync.py
```

### 10.2 jvQuant 模式

设置：

```env
DATA_PROVIDER=jvquant
JVQUANT_TOKEN=你的token
JVQUANT_CATE=stock
JVQUANT_FQ=不复权
JVQUANT_LOG_LEVEL=20
```

探测原始返回：

```bash
python scripts/jvquant_probe.py
```

注意事项：

1. 当前接入调用签名为：`sqlclient.kline(code, cate, fq, type, limit)`。
2. `timeframe` 映射：`1d/day -> day`、`1w/week -> week`、`1mo/month -> month`。
3. jvQuant `kline` 是按 `limit` 倒查，非按时间段直接筛选；项目中会先估算 `limit`，再按 `start/end` 本地过滤。
4. 若网络无法访问 `jvquant.com`，会出现无法分配服务器地址，导致返回空数据。

## 11. 运行流程（一次请求）

以 `POST /api/v1/klines/sync` 为例：

1. 路由接收请求并做参数校验。
2. 依赖注入创建 `SyncService`。
3. `SyncService` 调用当前 Provider 拉取 K 线。
4. 对每条 K 线执行 `normalized()` 与 `validate()`。
5. Repository 执行 MySQL upsert。
6. 返回同步统计信息。

<a id="debugging"></a>
## 12. 错误处理与排错

常见问题：

1. `JVQUANT_TOKEN is required`：配置了 `DATA_PROVIDER=jvquant` 但未填 token。
2. `jvQuant package is not installed`：当前 Python 环境未安装 `jvQuant`。
3. MySQL 连接失败：检查 `MYSQL_HOST/PORT/USER/PASSWORD/DB`。
4. API 无数据：检查同步时间窗口、timeframe、symbol 和数据源返回。
5. jvQuant 无法获取服务器地址：通常是网络或 DNS 问题。

推荐排查顺序：

1. 先 `GET /api/v1/health`。
2. 再用 `python scripts/demo_sync.py` 验证本地链路。
3. 再切到 jvquant，先跑 `python scripts/jvquant_probe.py`。
4. 最后调用同步 API 验证入库。

## 13. 开发建议与下一步

建议优先完成：

1. 固化 jvQuant 返回字段映射（基于你本地真实 payload）。
2. 增加单元测试：`KLine.validate`、repository upsert、API 参数校验。
3. 增量同步任务化（按 symbol/timeframe 的水位线）。
4. 补齐分析模块（pandas 指标、策略信号、可视化接口）。

中期扩展：

1. 引入 Alembic 管理数据库迁移。
2. 接入缓存与任务队列（Redis + Celery/APScheduler）。
3. 增加鉴权、审计日志、监控指标。

## 14. 关键文件索引

1. 应用入口：`/home/paperminer/Kline/app/main.py`
2. 配置：`/home/paperminer/Kline/app/core/config.py`
3. K 线实体：`/home/paperminer/Kline/app/domain/entities/kline.py`
4. 同步服务：`/home/paperminer/Kline/app/application/services/sync_service.py`
5. 查询服务：`/home/paperminer/Kline/app/application/services/query_service.py`
6. MySQL 仓储：`/home/paperminer/Kline/app/infrastructure/repositories_mysql.py`
7. jvQuant provider：`/home/paperminer/Kline/app/infrastructure/providers/jvquant_provider.py`
8. API 路由：`/home/paperminer/Kline/app/interface/api/routes/kline.py`
9. 建表脚本：`/home/paperminer/Kline/scripts/create_tables.py`
10. jvQuant 探测脚本：`/home/paperminer/Kline/scripts/jvquant_probe.py`


<a id="daily-notes"></a>
## 15. 今日对话补充（2026-03-10）

### 15.1 VSCode 启动与 `ModuleNotFoundError: No module named 'app'`

现象：直接运行文件路径时可能报错，例如：

```bash
python /home/paperminer/Kline/app/infrastructure/providers/jvquant_provider.py
```

原因：直接运行文件时，`app` 包根路径不在 `sys.path`。

推荐做法：

1. 使用模块方式运行（推荐）

```bash
cd /home/paperminer/Kline
python -m app.infrastructure.providers.jvquant_provider
```

2. 或设置 `PYTHONPATH`

```bash
PYTHONPATH=/home/paperminer/Kline python /home/paperminer/Kline/app/infrastructure/providers/jvquant_provider.py
```

已提供 VSCode 配置：

1. `/home/paperminer/Kline/.vscode/launch.json`
2. `/home/paperminer/Kline/.vscode/settings.json`

### 15.2 `jvquant_probe.py` 已支持读取 `.env`

`scripts/jvquant_probe.py` 当前读取顺序：

1. 先读系统环境变量。
2. 未命中则读项目根目录 `.env`。

因此可直接在 `.env` 配置 `JVQUANT_TOKEN` 后运行：

```bash
cd /home/paperminer/Kline
python scripts/jvquant_probe.py
```

### 15.3 jvQuant K 线返回结构已按官方样例适配

已按如下结构完成解析（含中文字段映射）：

```python
{
  "code": 0,
  "message": "",
  "data": {
    "fields": ["日期", "开盘", "收盘", "最高", "最低", "成交量", "成交额", ...],
    "list": [["2026-03-10", "10.77", "10.81", ...], ...]
  }
}
```

解析规则：

1. `fields + list` 会映射为标准字段：`date/open/close/high/low/volume/amount`。
2. `code != 0` 时抛出运行时异常，提示 `message`。
3. 转换为 `KLine` 后统一做时间与数值标准化。

### 15.4 为什么 `GET /api/v1/klines` 可能返回 `[]`

当前接口是“查库接口”，不会自动拉取上游数据。

必须先执行同步：

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/klines/sync" \
  -H "Content-Type: application/json" \
  -d '{
    "symbol":"600519",
    "timeframe":"1d",
    "start":"2026-02-01T00:00:00Z",
    "end":"2026-03-10T00:00:00Z"
  }'
```

再执行查询。建议查询参数使用带时区 ISO 格式（`...Z`）：

```bash
curl "http://127.0.0.1:8000/api/v1/klines?symbol=600519&timeframe=1d&start=2026-02-01T00:00:00Z&end=2026-03-10T23:59:59Z&limit=50"
```

### 15.5 模块级 `__main__` 测试入口

`app/` 下所有功能模块（非 `__init__.py`）已增加 `if __name__ == "__main__"` 的 smoke test。

运行建议：

1. 优先用 `python -m app.xxx` 方式运行。
2. 直接执行文件路径时需确保 `PYTHONPATH` 正确。

示例：

```bash
cd /home/paperminer/Kline
python -m app.application.services.sync_service
python -m app.infrastructure.providers.jvquant_provider
```

