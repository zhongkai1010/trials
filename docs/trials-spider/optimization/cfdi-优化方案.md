# CFDI 项目优化方案

> 生成日期：2026-06-12
> 分析范围：`trials-spider/apps/cfdi` 全部源码

---

## 第一部分：项目全面分析

### 1.1 项目概述

CFDI（临床试验机构备案）数据采集系统，从国家药监局备案平台采集药物与医疗器械临床试验机构备案数据，经下载、解析、地址补全、地理编码、研究者/监督检查同步、归档等 13 个步骤完成全流程数据处理。

### 1.2 架构设计

```
apps/cfdi/
├── __init__.py          # 将 apps/cfdi 加入 sys.path
├── __main__.py          # python -m apps.cfdi 入口
├── main.py              # Pipeline 编排：注册 ORM → 按序执行 13 个 Worker
├── config.ini           # 全局配置（main/log/database/api/drug/medical_device/cfdi + 各 worker 节）
├── constants.py         # 各 worker SECTION 常量
├── utils/
│   ├── config.py        # 各 worker 配置加载函数（已弃用，与 run.py 内 load_config 重复）
│   ├── geocoder.py      # 腾讯地图地理编码 API 封装
│   ├── page.py          # HTML 解析工具（药物/医疗器械结构化提取）
│   ├── request.py       # 页面下载与保存
│   └── types.py         # Config dataclass 定义（已弃用，与 run.py 内 Config 重复）
└── workers/
    ├── __init__.py      # importlib 延迟加载，导出 13 个 Worker 类
    ├── 1_scraper/       # 数据抓取
    ├── 2_unregister/    # 注销记录检测
    ├── 3_download/      # 数据下载
    ├── 4_update/        # 数据更新
    ├── 5_erratum/       # 文件勘误
    ├── 6_change/        # 机构变更比较
    ├── 7_parser/        # 数据解析
    ├── 8_address/       # 地址解析
    ├── 9_province/      # 省份补全
    ├── 10_geocoder/     # 地理编码
    ├── 11_investigator/ # 研究者数据同步
    ├── 12_inspection/   # 监督检查数据同步
    └── 13_archive/      # 数据归档
```

### 1.3 main.py 编排逻辑

```python
_WORKER_CLASSES = [
    ScraperWorker, UnregisterWorker, DownloadWorker, UpdateWorker,
    ErratumWorker, ChangeWorker, ParserWorker, AddressWorker,
    ProvinceWorker, GeocoderWorker, InvestigatorWorker, InspectionWorker,
    ArchiveWorker,
]
run_standard_pipeline(_WORKER_CLASSES, __file__)
```

- 注册 `database.models` ORM 元数据
- 通过 `run_standard_pipeline` 按序执行，每个 Worker 根据 `enabled` 配置决定是否跳过
- 单独运行入口：`python -m apps.cfdi`

### 1.4 config.ini 配置结构

| 节点 | 用途 | 被引用 Worker |
|------|------|---------------|
| `[main]` | 应用名称与前缀 | 全局 |
| `[log]` | 日志级别、路径、编码 | 全局 |
| `[database]` | SQLite 路径、WAL、超时 | 全部 Worker |
| `[api]` | 基础 URL、重试、超时、UA | 1_scraper, 2_unregister, 3_download, 4_update |
| `[drug]` | 药物分页参数 | 1_scraper |
| `[medical_device]` | 医疗器械分页参数 | 1_scraper |
| `[cfdi]` | 下载/保存目录、最大下载数 | 3_download ~ 7_parser |
| `[scraper]` ~ `[archive]` | 各 Worker 专属配置 | 对应 Worker |

### 1.5 Worker 职责与数据流

#### 1_scraper — 数据抓取

- **职责**：从 CFDI API 采集药物（handle06）与医疗器械（handle05）机构备案列表
- **流程**：加载配置 → 请求药物 API → 写入 cfdi_institution → 请求医疗器械 API → 写入 → 汇总
- **数据流**：API JSON → `CFDIInstitutionRepository.batch_insert_from_api` → SQLite
- **特点**：单线程，仅请求第 1 页（page_size=5000），不翻页

#### 2_unregister — 注销记录检测

- **职责**：对比 API 全量备案号与库内记录，标记已注销机构
- **流程**：加载配置 → 分页请求药物+医疗器械 API 收集全部备案号 → 查库内备案号 → 差集标记 is_deleted=1
- **数据流**：API JSON（全量备案号集合）∩ DB 备案号 → `mark_deleted_by_registration_numbers`
- **特点**：单线程，API 侧全量分页遍历

#### 3_download — 数据下载

- **职责**：多线程下载机构详情页 HTML
- **流程**：加载配置 → 查药物/医疗器械未下载数 → split_task_ranges → 多线程下载 → 标记 is_download=1
- **数据流**：DB(未下载记录) → HTTP 请求 → HTML 文件 → 更新 is_download 状态
- **特点**：多线程（默认 5），每线程独立 session

#### 4_update — 数据更新

- **职责**：多线程重新下载已变更机构的详情页
- **流程**：与 download 类似，查 is_update=0 的记录 → 下载 → 标记 is_update=1
- **数据流**：DB(未更新记录) → HTTP 请求 → HTML 文件 → 更新 is_update 状态
- **特点**：多线程（默认 5），有 update_count 限制每次处理量

#### 5_erratum — 文件勘误

- **职责**：按 HTML 内备案号重命名不一致的文件名
- **流程**：前置检查（is_update=1 且 is_deleted=0 须为 0）→ 遍历 HTML → 解析备案号 → 不一致则重命名
- **数据流**：HTML 文件 → 解析备案号 → shutil.move 重命名
- **特点**：单线程，通过临时目录中转避免同名冲突

#### 6_change — 机构变更比较

- **职责**：比对 HTML 解析数据与库中数据，写入变更表
- **流程**：前置检查 → 遍历 HTML → 解析 → 与库中记录逐字段比较 → 有差异写入 cfdi_institution_change
- **数据流**：HTML → parse_from_html → DB 旧值 → 差异 → `CFDIInstitutionChangeRepository.upsert`
- **特点**：单线程，比较 11 个业务字段

#### 7_parser — 数据解析

- **职责**：多线程解析 HTML 并更新 cfdi_institution 业务字段
- **流程**：前置检查 → 遍历 HTML 文件 → split_task_ranges → 多线程解析 → 更新 DB
- **数据流**：HTML → parse_from_html → `update_institution_data` → DB
- **特点**：多线程（默认 20），每线程独立 session

#### 8_address — 地址解析

- **职责**：多线程解析地址字段并补全省市区
- **流程**：加载区域 JSON → 查待解析记录 → split_task_ranges → 多线程解析 → 更新省市区
- **数据流**：DB(address) + region JSON → `parse_address_with_region_json` → `update_province_city_district`
- **特点**：多线程（默认 4），依赖外部 address.json

#### 9_province — 省份补全

- **职责**：对缺少省份的记录，通过机构名+地址拼接解析补全
- **流程**：查缺少省份的记录 → 加载区域 JSON → split_task_ranges → 多线程补全
- **数据流**：DB(无省份记录) + region JSON → 先试 other_address 再试 address → 更新省市区
- **特点**：多线程（默认 4），优先使用 other_address 解析

#### 10_geocoder — 地理编码

- **职责**：通过腾讯地图 API 补全缺少市/区的记录
- **流程**：查缺少市或区的记录 → 逐条调用 API → 提取省市区 → 更新 DB（标记 is_manual=1）
- **数据流**：DB(无市/区记录) → 腾讯地图 API → `update_province_city_district(is_manual=1)`
- **特点**：单线程，有请求延迟，API Key 从 config.ini [geocoder] 节读取

#### 11_investigator — 研究者数据同步

- **职责**：从机构 JSON 字段同步研究者到 cfdi_investigator 明细表
- **流程**：查含研究者 JSON 的机构 → split_task_ranges → 多线程 sync_from_json
- **数据流**：DB(registered_specialty_and_principal_investigator JSON) → `CFDIInvestigatorRepository.sync_from_json`
- **特点**：多线程（默认 3）

#### 12_inspection — 监督检查数据同步

- **职责**：从机构 JSON 字段同步监督检查到 cfdi_inspection 明细表
- **流程**：与 investigator 结构相同，使用 CFDIInspectionRepository
- **数据流**：DB(supervision_inspection_info JSON) → `CFIInspectionRepository.sync_from_json`
- **特点**：多线程（默认 20）

#### 13_archive — 数据归档

- **职责**：复制/压缩下载文件并重置机构状态标志
- **流程**：前置检查（is_update=0 且 is_deleted=0 须为 0）→ 复制到 save_dir/all → 压缩为 YYYYMMDD.zip → 重置 is_update 和 is_parsed
- **数据流**：download_dir → save_dir/all + save_dir/YYYYMMDD.zip → DB(reset flags)
- **特点**：单线程，归档后清空下载目录

### 1.6 utils/ 工具模块功能

| 模块 | 功能 | 状态 |
|------|------|------|
| `config.py` | 各 Worker 配置加载函数（load_scraper_config 等 13 个） | ⚠️ 已弃用，与 run.py 内 load_config 重复 |
| `types.py` | Config dataclass 定义（CFDIConfig, APIConfig, ScraperConfig 等 13 个） | ⚠️ 已弃用，与 run.py 内 Config 重复 |
| `geocoder.py` | 腾讯地图地理编码 API 调用与结果解析 | ✅ 在用（API Key 已移至 config.ini） |
| `page.py` | HTML 解析：药物/医疗器械结构化提取、备案号提取、HTML 标签检测 | ✅ 在用 |
| `request.py` | 页面下载与保存：根据备案号前缀选择 method、HTTP 请求、文件写入 | ✅ 在用 |

---

## 第二部分：缺陷与问题识别

### 2.1 严重缺陷（Bug）

| # | 位置 | 问题描述 | 优先级 | 状态 |
|---|------|---------|--------|------|
| B-1 | `4_update/run.py:76` | **配置键名不匹配**：`self.config.getint(sec, "max_page_count", fallback=500)` 读取 `max_page_count`，但 config.ini 中键名为 `update_count`，导致配置值永远不会被读取，始终使用 fallback=500 | 🔴 高 | ✅ 已修复 |
| B-2 | `utils/geocoder.py:14` | **API Key 硬编码在源码中**：`TENCENT_MAP_API_KEY = "2E3BZ-7KDWX-..."` 直接写在代码里，存在安全风险，且无法通过配置文件更换 | 🔴 高 | ✅ 已修复 |
| B-3 | `4_update/run.py:289-290` | **硬编码重试参数**：`retry_count=3, request_delay=1.0` 硬编码在 `_process_range` 中，未使用 `cfg.retry_count` 和 `cfg.request_delay`，导致配置文件的 API 重试设置对更新 Worker 无效 | 🔴 高 | ✅ 已修复 |
| B-4 | `1_scraper/run.py:222-231` | **仅抓取第 1 页**：`_fetch_and_insert` 只请求 `curPage=start_page`（默认 1），不翻页。若数据量超过 page_size（5000），超出部分将丢失。与 UnregisterWorker 的全量分页遍历逻辑不一致 | 🟡 中 ✅ 已修复 |
| B-5 | `7_parser/run.py:219-220` | **空解析结果视为成功**：`parse_from_html` 返回空字典时，`_process_single_institution` 返回 `(True, False)` 即"成功且未跳过"，但实际未写入任何数据，应视为跳过 | 🟡 中 |
| B-6 | `13_archive/run.py:207-213` | **归档压缩后删除源文件无原子保护**：zip 写入成功后逐个删除 download_dir 中的文件，若中途出错会导致部分文件已删、部分未删的不一致状态 | 🟡 中 |

### 2.2 违反 Worker 开发规范

| # | 规范项 | 问题描述 | 涉及 Worker | 优先级 |
|---|--------|---------|-------------|--------|
| S-1 | 禁止 `utils/config.py` 按 worker 拆加载函数 | `utils/config.py` 包含 13 个 `load_xxx_config` 函数，与各 Worker `run.py` 内 `load_config()` 完全重复。规范明确禁止恢复此类跨 worker 配置函数 | 全部 | 🔴 高 |
| S-2 | 禁止独立 `_load_xxx_config` 函数 | `utils/types.py` 定义了 13 个 Config dataclass（CFDIConfig, APIConfig, ScraperConfig 等），与各 Worker `run.py` 内的 Config 类完全重复 | 全部 | 🔴 高 |
| S-3 | 批量写入须分批提交+逐条回退 | ParserWorker、AddressWorker、ProvinceWorker、InvestigatorWorker、InspectionWorker 均为逐条更新且无分批机制；单条失败仅计数不重试 | 7,8,9,11,12 | 🟡 中 |
| S-4 | run.py 中 if/for/函数调用须加单行中文注释 | 多数 Worker 的 `_process_range` 内 `for` 循环、`if` 判断、函数调用缺少业务意图注释 | 全部 | 🟡 中 |
| S-5 | 函数排序：自底向上，公共函数在文件最底部 | 所有 Worker 的 `load_config`（公共）放在文件顶部，`_api_headers`/`_fetch_and_insert`（底层）放在底部，与规范要求的"被调用函数在上、调用函数在下、公共函数最底"相反 | 全部 | 🟡 中 |
| S-6 | Worker `__init__.py` 应导出 Worker 和 Config | 各 Worker 目录的 `__init__.py` 均为空文件，未导出 Worker 和 Config 类 | 全部 Worker 目录 | 🟢 低 |
| S-7 | 私有函数须以 `_` 开头 | `utils/page.py` 中 `parse_drug_from_html`、`parse_medical_device_from_html`、`has_html_tags` 为模块内部函数但无 `_` 前缀；`_get_field_value_by_label` 正确使用了 `_` 前缀 | utils/page.py | 🟢 低 |

### 2.3 代码质量问题

| # | 位置 | 问题描述 | 优先级 |
|---|------|---------|--------|
| Q-1 | `1_scraper/run.py:152-153` | **冗余异常处理**：`except DatabaseError: raise` 无实际作用，DatabaseError 本身会向上传播 | 🟢 低 |
| Q-2 | `1_scraper/run.py:182-195` 与 `2_unregister/run.py:156-168` | **`_api_headers` 方法重复**：ScraperWorker 和 UnregisterWorker 的 `_api_headers` 实现完全相同 | 🟢 低 |
| Q-3 | `utils/types.py:12-49` | **异常的 docstring 格式**：CFDIConfig 字段使用三引号字符串作为注释，不符合 Python 标准 docstring 或行内注释规范 | 🟢 低 |
| Q-4 | `7_parser/run.py:282` | **日志级别不当**：每条成功记录都输出 `logger.info`，数据量大时产生海量日志，应为 `logger.debug` | 🟡 中 |
| Q-5 | `utils/geocoder.py:37` | **直接使用 `requests` 库**：未复用项目 `common.http` 模块，绕过了统一的重试和日志机制 | 🟡 中 |
| Q-6 | 多个 Worker | **Session 管理方式不一致**：ScraperWorker/UnregisterWorker/DownloadWorker/UpdateWorker 使用 `init_db(cfg)` + `get_session_local()()`；其余 Worker 使用 `session_scope(cfg)`，应统一 | 🟡 中 |
| Q-7 | `9_province/run.py:261-276` | **嵌套 if 过深**：`_fill_province_for_row` 中存在多层 if 嵌套（other_address 判断 → combined_other 判断 → province 判断 → address 判断），违反控制流扁平化规范 | 🟡 中 |
| Q-8 | `constants.py` | **模块无 docstring**：文件缺少模块级文档字符串 | 🟢 低 |

### 2.4 具体修改建议

#### B-1 修复：UpdateWorker 配置键名 ✅ 已修复

```python
# 4_update/run.py:76 — 修改前
update_count = self.config.getint(sec, "max_page_count", fallback=500)

# 修改后
update_count = self.config.getint(sec, "update_count", fallback=500)
```

同时 `utils/config.py:199` 也存在相同问题，但该文件整体应删除（见 S-1）。

#### B-2 修复：API Key 移至配置文件 ✅ 已修复

```ini
; config.ini 新增
[geocoder]
api_key = ${TENCENT_MAP_API_KEY}
api_url = https://apis.map.qq.com/ws/geocoder/v1/
```

```python
# utils/geocoder.py — 从配置读取
def call_geocoder_api(address, logger, timeout=10, api_key=None, api_url=None):
    if not api_key:
        raise ValueError("geocoder api_key 未配置")
    params = {"key": api_key, "address": address.strip()}
    response = requests.get(api_url or TENCENT_MAP_API_URL, params=params, timeout=timeout)
```

#### B-3 修复：UpdateWorker 使用配置中的重试参数 ✅ 已修复

```python
# 4_update/run.py:289-290 — 修改前
retry_count=3,
request_delay=1.0,

# 修改后
retry_count=cfg.retry_count,
request_delay=cfg.request_delay,
```

#### S-1/S-2 修复：删除冗余 utils 模块

- 删除 `utils/config.py`（13 个 load 函数与 run.py 内 load_config 完全重复）
- 删除 `utils/types.py`（13 个 Config 类与 run.py 内 Config 完全重复）
- 保留 `utils/geocoder.py`、`utils/page.py`、`utils/request.py`

#### S-5 修复：函数排序调整（以 ScraperWorker 为例）

```python
# 正确排序：底层 → 高层 → 公共
class ScraperWorker(BaseWorker):
    SECTION: ClassVar[str] = "scraper"

    @staticmethod
    def _api_headers(cfg): ...          # 底层：被 _fetch_and_insert 调用

    @staticmethod
    def _fetch_and_insert(...): ...     # 中层：被 _scrape_drug/_scrape_medical_device 调用

    def _scrape_drug(self, cfg): ...    # 高层：被 _execute_steps 调用

    def _scrape_medical_device(self, cfg): ...  # 高层：被 _execute_steps 调用

    def _execute_steps(self): ...       # 顶层：步骤编排

    def load_config(self): ...          # 公共：文件最底部
```

#### S-4 修复：补充单行中文注释（示例）

```python
# 3_download/run.py _process_range 内
for registration_number, company_id in institutions_list:  # 逐条下载当前分片内的机构详情页
    success = download_and_save_page(...)                   # 下载并保存 HTML 文件
    if success:                                             # 下载成功，更新数据库状态
        inserted += 1
        try:
            repo.update_download_status(registration_number, 1)  # 标记为已下载
        except Exception as exc:                            # 状态更新失败不影响下载计数
            logger.warning(...)
    else:                                                   # 下载失败，计入错误
        error += 1
```

---

## 第三部分：优化提效建议

### 3.1 性能瓶颈优化

| # | 优化项 | 现状 | 优化方案 | 预期收益 | 优先级 |
|---|--------|------|---------|---------|--------|
| P-1 | GeocoderWorker 单线程串行 | 逐条调用 API，有 request_delay=0.1s，1000 条需 ~100s+ | 改为多线程 + 令牌桶限流（如 3 线程、每秒 10 请求），复用 split_task_ranges + run_thread_pool 模式 | 吞吐量提升 3~5 倍 | 🟡 中 |
| P-2 | ScraperWorker 不翻页 | 仅请求第 1 页（page_size=5000），超出部分丢失 | 参考 UnregisterWorker 的分页逻辑，循环请求直到 `len(data_list) < page_size` | 数据完整性保障 | 🔴 高 ✅ 已完成 |
| P-3 | ParserWorker 逐条更新 DB | 每条记录单独 `update_institution_data`，频繁 commit | 收集批量更新，每 200~500 条批量提交 + 逐条回退 | 减少事务开销，提升写入速度 3~5 倍 | 🟡 中 |
| P-4 | AddressWorker/ProvinceWorker 逐条更新 | 同 P-3 | 同 P-3 方案 | 同 P-3 | 🟡 中 |
| P-5 | InvestigatorWorker/InspectionWorker 逐条 sync | 同 P-3 | 同 P-3 方案 | 同 P-3 | 🟡 中 |
| P-6 | ChangeWorker 单线程遍历 | 遍历所有 HTML 逐条比较，文件多时耗时长 | 改为多线程：按文件列表分片，每线程独立 session + 进度条 | 处理速度随线程数线性提升 | 🟢 低 |
| P-7 | ErratumWorker 单线程文件遍历 | 遍历 HTML 逐个解析+重命名 | 文件重命名是 I/O 密集型，可多线程分片处理 | 中等提升 | 🟢 低 |

### 3.2 冗余代码消除

| # | 冗余项 | 涉及文件 | 优化方案 | 优先级 |
|---|--------|---------|---------|--------|
| R-1 | `utils/config.py` 全文冗余 | `utils/config.py`（475 行） | 删除整个文件。各 Worker 已在 run.py 的 `load_config()` 中内联读取配置，此文件完全不被调用 | 🔴 高 |
| R-2 | `utils/types.py` 全文冗余 | `utils/types.py`（180 行） | 删除整个文件。各 Worker 已在 run.py 中定义自己的 Config dataclass | 🔴 高 |
| R-3 | Scraper/Unregister 的 `_api_headers` 重复 | `1_scraper/run.py:182-195`、`2_unregister/run.py:156-168` | 提取到 `utils/request.py` 作为公共函数 `build_cfdi_api_headers(user_agent, referer)` | 🟢 低 |
| R-4 | Download/Update 的 `_process_range` 高度相似 | `3_download/run.py:226-312`、`4_update/run.py:232-318` | 按 Worker 规范，保持独立可读性，不抽取基类。但可提取下载+状态更新的公共逻辑到 `utils/request.py` | 🟢 低 |
| R-5 | Investigator/Inspection Worker 结构几乎相同 | `11_investigator/run.py`、`12_inspection/run.py` | 按 Worker 规范保持独立，不抽取中间基类 | 🟢 低 |
| R-6 | 多个 Worker 重复读取 `[cfdi]` 配置 | Scraper/Unregister/Download/Update/Erratum/Change/Parser/Address 的 `load_config` | 按 Worker 规范，配置加载内联在 `load_config()` 中是正确做法，保持现状 | — |

### 3.3 可复用性提升

| # | 优化项 | 现状 | 优化方案 | 优先级 |
|---|--------|------|---------|--------|
| U-1 | 地理编码 API 调用未复用 common.http | `utils/geocoder.py` 直接使用 `requests` 库 | 改用 `common.http.get_request_json`，统一重试、超时、日志机制 | 🟡 中 |
| U-2 | Session 管理方式不统一 | 部分 Worker 用 `init_db + get_session_local`，部分用 `session_scope` | 统一为 `session_scope(cfg)` 模式，更简洁且自动管理事务 | 🟡 中 |
| U-3 | 前置检查逻辑重复 | Erratum/Change/Parser/Archive 都有"检查 is_update/is_deleted 数量"的前置检查 | 提取为 `CFDIInstitutionRepository` 的业务方法 + Worker 基类的通用检查方法（不抽中间基类，而是提供工具函数） | 🟢 低 |

### 3.4 健壮性增强

| # | 优化项 | 现状 | 优化方案 | 优先级 |
|---|--------|------|---------|--------|
| H-1 | ArchiveWorker 归档无原子保护 | zip 成功后逐个删源文件，中途失败导致不一致 | 先 zip → 校验 zip 完整性 → 全部成功后再批量删除；或采用"先移到 .temp 再 zip"的两阶段方案 | 🟡 中 |
| H-2 | GeocoderWorker 无退避机制 | API 限流或 Key 失效时，所有后续请求持续失败 | 增加 HTTP 429/403 检测，遇到时指数退避或直接中止 | 🟡 中 |
| H-3 | DownloadWorker 下载成功但状态更新失败 | 下载成功后 `update_download_status` 异常仅 warning，文件已存在但 DB 未标记 | 将状态更新失败计入特殊统计，支持后续重跑修复 | 🟢 低 |
| H-4 | ScraperWorker API 返回非列表数据未校验 | `data_list = result.get("data", [])` 未校验 data 是否为 list | 增加 `isinstance(data_list, list)` 校验 | 🟢 低 |

### 3.5 优化实施路线图

#### 阶段一：紧急修复（1~2 天）

1. **修复 B-1** ✅ 已修复：UpdateWorker 配置键名 `max_page_count` → `update_count`
2. **修复 B-3** ✅ 已修复：UpdateWorker 硬编码重试参数改为使用 cfg 值
3. **修复 B-2** ✅ 已修复：API Key 移至 config.ini，代码从配置读取
4. **删除 R-1/R-2**：移除 `utils/config.py` 和 `utils/types.py`

#### 阶段二：规范对齐（3~5 天）

1. **修复 S-5**：所有 Worker run.py 函数排序调整为自底向上
2. **修复 S-4**：补充 if/for/函数调用的单行中文注释
3. **修复 S-3**：为逐条更新的 Worker 增加分批提交 + 逐条回退机制
4. **修复 Q-6**：统一 Session 管理方式为 `session_scope(cfg)`
5. **修复 Q-4**：ParserWorker 成功日志降级为 debug
6. **修复 Q-7**：ProvinceWorker._fill_province_for_row 控制流扁平化

#### 阶段三：性能与健壮性（5~7 天）

1. **实施 P-2** ✅ 已完成：ScraperWorker 增加分页逻辑，药物/医疗器械均循环请求至空页或返回数小于 page_size
2. **实施 P-1**：GeocoderWorker 多线程 + 限流
3. **实施 P-3/P-4/P-5**：批量写入优化
4. **实施 H-1**：ArchiveWorker 归档原子保护
5. **实施 H-2**：GeocoderWorker 退避机制
6. **修复 U-1**：geocoder.py 复用 common.http

#### 阶段四：低优先级优化（按需）

1. **修复 S-6/S-7**：Worker `__init__.py` 导出、page.py 私有函数命名
2. **实施 P-6/P-7**：ChangeWorker/ErratumWorker 多线程
3. **修复 B-5**：ParserWorker 空解析结果处理
4. **修复 Q-1/Q-2/Q-3/Q-8**：代码风格细节

---

## 附录：Worker 规范合规检查矩阵

| 检查项 | 1_scraper | 2_unregister | 3_download | 4_update | 5_erratum | 6_change | 7_parser | 8_address | 9_province | 10_geocoder | 11_investigator | 12_inspection | 13_archive |
|--------|:---------:|:------------:|:----------:|:--------:|:---------:|:--------:|:--------:|:---------:|:----------:|:-----------:|:---------------:|:-------------:|:----------:|
| 继承 BaseWorker | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Config dataclass | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 无 def run() 兼容入口 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 无独立 task.py | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 无 _Holder 间接提交 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 无独立 _load_xxx_config | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 无 apps/*/database/ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| with self.step 编排 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 多线程用 split+pool+@staticmethod | ✅ | — | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | — | ✅ | ✅ | — |
| 批量写入分批+逐条回退 | — | — | ❌ | ❌ | — | — | ❌ | ❌ | ❌ | — | ❌ | ❌ | — |
| if/for/调用有中文注释 | ❌ | ❌ | ❌ | ❌ | ⚠️ | ⚠️ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| 私有函数 _ 前缀 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 函数排序自底向上 | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| docstring 完整 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ |

> ✅ 合格 | ⚠️ 部分合格 | ❌ 不合格 | — 不适用（单线程 Worker 无批量写入/多线程要求）
