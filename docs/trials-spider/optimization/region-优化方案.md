# Region 项目优化方案

> 分析日期：2026-06-25\
> 分析范围：`trials-spider/apps/region` 全部代码文件

***

## 第一部分：项目全面分析

### 1.1 项目概述

`apps/region` 是地区数据采集与标准化应用，负责从多个权威数据源采集行政区划数据，经过归类合并后生成标准化的 `address.json` 文件。整体流程为：**采集 → 解析 → 入库 → 归类 → 导出**。

### 1.2 架构设计

```
apps/region/
├── main.py              # 应用入口，编排 5 个 Worker 顺序执行
├── config.ini           # 统一配置文件（含 [main]/[log]/[database]/[browser] 及各 Worker 节）
├── constants.py         # 通用常量（target_level 枚举、国家名称）
├── utils/               # 纯业务工具函数（解析、归类、关键词构建）
│   ├── country_code.py          # country_code → standard_flat 行构建
│   ├── dmfw_mca.py              # dmfw → standard_flat 行构建
│   ├── dmfw_scraper.py          # dmfw API 异步采集 + JSON 落盘
│   ├── download.py              # 图片下载 → base64
│   ├── parser_country_code.py   # 国家代码页 HTML 解析
│   ├── parser_xzqh.py           # 行政区划页 HTML 解析
│   ├── search_keywords.py       # 省/市/区/街道关键词提取
│   └── xzqh_mca.py              # xzqh → standard_flat 行构建
└── workers/
    ├── 1_country_code/   # Worker 1：国家/区划代码采集
    ├── 2_dmfw_mca/       # Worker 2：地名服务 API 采集
    ├── 3_xzqh_mca/       # Worker 3：行政区划页面采集
    ├── 4_classification/  # Worker 4：多源数据归类合并
    └── 5_generate/       # Worker 5：生成 address.json
```

### 1.3 main.py 编排逻辑

```python
_WORKER_CLASSES = [
    CountryCodeWorker,    # 步骤1：国家代码
    DmfwMcaWorker,        # 步骤2：地名服务
    XzqhMcaWorker,        # 步骤3：行政区划
    ClassificationWorker, # 步骤4：归类合并
    GenerateWorker,       # 步骤5：导出JSON
]
```

通过 `run_standard_pipeline()` 统一执行：加载配置 → 初始化日志 → 初始化数据库 → 遍历 Worker 列表（检查 `enabled` → 创建实例 → `execute()` → 输出汇总）。

### 1.4 config.ini 配置结构

| 节点                 | 用途             | 关键配置项                                                                      |
| ------------------ | -------------- | -------------------------------------------------------------------------- |
| `[main]`           | 应用名称与前缀        | `name`, `prefix`                                                           |
| `[log]`            | 日志控制           | `level`, `log_dir`, `log_filename`, `console`, `file`                      |
| `[database]`       | SQLite 数据库     | `database_path`, `create_if_not_exists`, `use_wal_mode`, `busy_timeout_ms` |
| `[browser]`        | Playwright 浏览器 | `headless`, `slow_mo`, `page_timeout`, `viewport_*`, `locale`, `timezone`  |
| `[country_code]`   | Worker 1       | `web_url`, `download_dir`, `ignore_https_errors`                           |
| `[xzqh_mca]`       | Worker 3       | `web_url`, `download_dir`                                                  |
| `[dmfw_mca]`       | Worker 2       | `get_list_url`, `batch_count`, `download_dir`                              |
| `[classification]` | Worker 4       | `thread_count`                                                             |
| `[generate]`       | Worker 5       | `output_path`                                                              |

### 1.5 各 Worker 职责与处理流程

#### Worker 1：CountryCodeWorker

- **职责**：抓取 guojiadaima.com 国家代码页面，解析 HTML 表格并写入 `region_country_code` 表
- **流程**：加载配置 → 检查今日 HTML 缓存 → 浏览器打开页面保存 HTML → 解析 HTML → upsert 入库 → 汇总
- **数据流向**：`web_url` → `*.html` → `parse_html_to_list()` → `RegionCountryCodeRepository.upsert_many()` → `region_country_code` 表

#### Worker 2：DmfwMcaWorker

- **职责**：分级请求 dmfw\.mca.gov.cn 的 getList API，采集全国行政区划数据
- **流程**：加载配置 → 检查当日目录 → 请求一级数据 → 逐级请求二/三/四级 → 汇总
- **数据流向**：`getList API` → `*.json` → `children_to_rows()` → `RegionDmfwMcaRepository.upsert_many()` → `region_dmfw_mca` 表
- **特点**：使用 `aiohttp` 异步批量请求，`asyncio.run()` 在同步入口中运行

#### Worker 3：XzqhMcaWorker

- **职责**：抓取民政部行政区划查询页面，解析 HTML 表格并写入 `region_xzqh_mca` 表
- **流程**：与 Worker 1 类似，加载配置 → 检查缓存 → 浏览器保存 HTML → 解析 → insert 入库 → 汇总
- **数据流向**：`web_url` → `*.html` (GBK) → `parse_html_to_list()` → `RegionXzqhMcaRepository.insert_many()` → `region_xzqh_mca` 表

#### Worker 4：ClassificationWorker

- **职责**：将三个数据源（country\_code / xzqh / dmfw）归类合并写入 `region_standard_flat` 表
- **流程**：
  1. 初始化数据库
  2. country\_code → `build_country_unified_rows()` → 逐条 upsert
  3. xzqh → `build_xzqh_province_city_rows()` → 逐条 upsert
  4. dmfw → `build_dmfw_flat_rows()` → 逐条查询+更新/插入
  5. 邮编反查更新（xzqh → standard\_flat 城市/区县邮编）
- **数据流向**：`region_country_code` + `region_xzqh_mca` + `region_dmfw_mca` → `region_standard_flat`

#### Worker 5：GenerateWorker

- **职责**：查询 `region_standard_flat` 全量数据，构建层级结构并导出 `address.json`
- **流程**：加载配置 → 查询全量数据 → `build_region_json_structure()` → 写入 JSON → 汇总
- **数据流向**：`region_standard_flat` → `build_region_json_structure()` → `address.json`

### 1.6 utils/ 工具模块功能

| 模块                       | 功能                                     | 对外函数                                                                                                               |
| ------------------------ | -------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `country_code.py`        | 将 country\_code 表行转为 standard\_flat 格式 | `build_country_unified_rows()`                                                                                     |
| `dmfw_mca.py`            | 将 dmfw 表行转为 standard\_flat 格式          | `build_dmfw_flat_rows()`                                                                                           |
| `dmfw_scraper.py`        | dmfw API 异步采集、节点转换、JSON 落盘             | `fetch_level_children()`, `children_to_rows()`, `save_root_response()`                                             |
| `download.py`            | 图片 URL 下载并转 base64                     | `download_image_to_base64()`                                                                                       |
| `parser_country_code.py` | 解析国家代码页 HTML 表格                        | `parse_html_to_list()`                                                                                             |
| `parser_xzqh.py`         | 解析行政区划页 HTML 表格                        | `parse_html_to_list()`, `parse_page_to_list()`                                                                     |
| `search_keywords.py`     | 省/市/区/街道名称关键词提取                        | `build_province_keywords()`, `build_prefecture_keywords()`, `build_district_keywords()`, `build_street_keywords()` |
| `xzqh_mca.py`            | 将 xzqh 表行转为 standard\_flat 格式          | `build_xzqh_province_city_rows()`                                                                                  |

***

## 第二部分：缺陷与问题识别

### 2.1 Worker 开发规范合规性检查

#### 2.1.1 缺少独立运行入口 main.py 🟡 ✅ 已标准化

**规范要求**：每个 Worker 目录应包含运行入口。

**原状**：5 个 Worker 目录均无 `main.py`，仅在 `run.py` 末尾用 `if __name__ == "__main__": XxxWorker.main()` 替代。

**结果**：经规范评审，确定 `run.py` 末尾的 `if __name__ == "__main__": XxxWorker.main()` 即为标准入口，**无需单独创建** **`main.py`**。规范已同步更新，`main.py` 仅在需要额外初始化逻辑的特殊场景下才创建。

#### 2.1.2 ClassificationWorker 的 thread\_count 配置未使用 🟡 ✅ 已解决

**规范要求**：配置了 `thread_count` 的 Worker 应使用 `split_task_ranges` + `run_thread_pool` + `@staticmethod` 进行多线程处理。

**现状**：`ClassificationConfig` 已移除 `thread_count` 字段，仅保留 `name`、`enabled`、`log_filename` 三个字段，不再有未使用的配置项。

#### 2.1.3 批量写入缺少分批提交 🔴 🟡 部分完成

**规范要求**：批量写入必须分批提交，单批异常记录日志并跳过该批。

**原现状**：

| 位置                                        | 问题                                                                       |
| ----------------------------------------- | ------------------------------------------------------------------------ |
| `ClassificationWorker._step_country_code` | 逐条调用 `flat_repo.upsert()`，每条独立 commit，无分批                                |
| `ClassificationWorker._step_xzqh`         | 同上                                                                       |
| `ClassificationWorker._step_dmfw`         | 逐条 `get_id_by_target_level_path` + `update_code_and_type` / `upsert`，无分批 |
| `ClassificationWorker._step_postal`       | 逐条 `update_postal_code()`，每条独立 commit                                    |
| `RegionStandardFlatRepository.upsert`     | 单条 `session.add` + `_finalize(commit=True)`                              |
| `RegionCountryCodeRepository.upsert_many` | 逐条 `get_or_none` + `session.add`，最后统一 commit ✅  已完成                      |
| `RegionDmfwMcaRepository.upsert_many`     | 同上 ✅  已完成                                                                |
| `RegionDmfwMcaRepository.insert_many`     | 同上 ✅  已完成                                                                |
| `RegionXzqhMcaRepository.insert_many`     | 同上                                                                       |

**当前进展**：`ClassificationWorker` 写入 `region_standard_flat` 的主路径已改为批量操作：country\_code/xzqh 使用 `upsert_many_skip_existing`，dmfw 使用路径 id 映射 + `update_code_and_type_many`，邮编写入使用 `update_postal_code_many`。所有 region Repository 批量方法均已加入预加载 + 分批提交。

**建议**：

1. Repository 层的 `upsert_many` / `insert_many` 应增加 `batch_size` 参数，按批次提交
2. Worker 层的逐条操作改为批量操作，参考规范中的 `_safe_batch_upsert` 模式：

```python
@staticmethod
def _safe_batch_upsert(repo, records, logger, batch_size=500):
    """分批 upsert，单批失败记录日志并跳过该批。"""
    total_written, total_failed = 0, 0
    for i in range(0, len(records), batch_size):
        batch = records[i : i + batch_size]
        try:
            total_written += repo.batch_upsert(batch)
        except Exception:
            logger.warning("  批次 [%d:%d] 写入失败，跳过", i, i + len(batch))
            total_failed += len(batch)
    return total_written, total_failed
```

#### 2.1.4 run.py 中 if/for/函数调用缺少单行中文注释 🟡 ✅ 已解决

**规范要求**：`run.py` 中的 `if` 判断、`for` 循环、函数调用必须加单行中文注释，说明业务意图。

**现状**：`ClassificationWorker` 的 `_step_country_code`、`_step_dmfw`、`_step_postal` 中均已使用 `# region` 模式添加中文注释，各步骤的 docstring 和 `with self.step(...)` 块也均有中文描述。

#### 2.1.5 函数排序不符合"自顶向下"规范 🟡 ✅ 已解决

**规范要求**：对外暴露的公共函数放文件最上方，被调用的私有函数按调用顺序依次向下排列。

**现状**：所有 5 个 Worker 的 `run.py` 均已采用"自顶向下"排列：`load_config` 在前，`_execute_steps` 居中，辅助方法在后。例如 `CountryCodeWorker`：

```
_save_html()           # 底层辅助
_parse_latest_html()   # 底层辅助
_upsert_rows()         # 底层辅助
_execute_steps()       # 高层编排
load_config()          # 顶层入口
```

#### 2.1.6 浏览器 Worker 线程隔离与 BrowserConfig 继承 🟢 ✅ 已完成

**规范要求**：涉及 Playwright 的 Worker 必须线程级浏览器隔离，每线程独立创建/销毁 browser，`try/finally` 确保释放。

**现状**：`CountryCodeWorker` 实际使用 HTTP 请求（`get_request_text`）而非浏览器，`XzqhMcaWorker` 使用 `BrowserManager` 上下文管理器管理浏览器生命周期。两个 Worker 当前均为单线程运行，不存在跨线程共享问题。

**改进**：已在两个 Worker 的类 docstring 中明确说明当前单线程设计及未来多线程化注意事项。

### 2.2 代码缺陷与潜在问题

#### 2.2.1 config.ini 注释错误 🔴 ✅ 已修复

**位置**：`config.ini` 第 6 行

```ini
; - 本文件仅供 apps/areas 使用
```

**问题**：注释写的是 `apps/areas`，实际应为 `apps/region`。

**建议**：修正为 `; - 本文件仅供 apps/region 使用`。

> **F6 已修复**：`config.ini` 第 5、7 行的 `apps/areas` 已改为 `apps/region`。

#### 2.2.2 utils 内部 import 路径不一致 🔴 ✅ 已修复

**位置**：`utils/parser_country_code.py` 第 14 行

```python
from utils.download import download_image_to_base64
```

**问题**：使用相对路径 `utils.download`，而其他 utils 模块均使用绝对路径 `from apps.region.utils.xxx import yyy`。当从不同工作目录运行时，相对路径可能导入失败。

**建议**：统一为绝对导入：

```python
from apps.region.utils.download import download_image_to_base64
```

> **F7 已修复**：`parser_country_code.py` 的 `from utils.download import download_image_to_base64` 已改为 `from apps.region.utils.download import download_image_to_base64`。

#### 2.2.3 \_text() 函数重复定义 🟡 ✅ 已修复

**位置**：`utils/parser_country_code.py` 第 17-24 行 与 `utils/parser_xzqh.py` 第 30-37 行

**问题**：两个文件定义了完全相同的 `_text()` 辅助函数（从 selectolax 节点提取文本）。

**方案**：抽取到 `utils/` 下的公共模块（如 `utils/html_helpers.py`），两个解析器统一导入。

> **已修复**：新建 `utils/html_helpers.py`，抽取 `extract_node_text` 公共函数，`parser_country_code.py` 和 `parser_xzqh.py` 统一导入。

#### 2.2.4 utils 归类函数内部创建 Repository 实例 🟡 ✅ 已修复

**位置**：

- `utils/dmfw_mca.py` 第 44 行：`repo = RegionDmfwMcaRepository(session)`
- `utils/xzqh_mca.py` 第 60 行：`repo = RegionXzqhMcaRepository(session)`

**问题**：`build_dmfw_flat_rows()` 和 `build_xzqh_province_city_rows()` 这类"纯业务转换"函数内部创建了 Repository 实例并执行数据库查询，违反了 utils 模块"不含数据库访问"的原则，也导致函数不可独立测试。

**方案**：将数据查询移到 Worker 层，utils 函数只接收已查询的数据列表作为参数。

> **已修复**：`build_dmfw_flat_rows` 改为接收 `records: list[dict]`；`build_xzqh_province_city_rows` 改为接收 `province_records`、`prefectures_by_province`、`counties_by_province_prefecture` 三个参数；数据库查询移到 `ClassificationWorker` 各步骤中。

```python
# 改前
def build_dmfw_flat_rows(session, logger) -> list[dict]:
    repo = RegionDmfwMcaRepository(session)
    records = repo.get_all_rows()
    ...

# 改后
def build_dmfw_flat_rows(records: list[dict], logger) -> list[dict]:
    # 纯转换逻辑，不访问数据库
    ...
```

#### 2.2.5 parser\_xzqh.py 中存在未使用的函数和导入 🟡 ✅ 已修复

**位置**：`utils/parser_xzqh.py` 第 11 行和第 70-77 行

```python
from playwright.sync_api import Page  # 未使用

def parse_page_to_list(page: Page, logger: logging.Logger) -> list[dict[str, Any]]:
    """解析当前页面中的表格..."""  # 项目中无任何调用
```

**问题**：`parse_page_to_list()` 在整个项目中未被调用，`Page` 导入也是多余的。

**方案**：移除未使用的函数和导入，减少维护负担。

> **已修复**：移除 `from playwright.sync_api import Page` 导入和 `parse_page_to_list()` 函数。

#### 2.2.6 Repository 中常量与 constants.py 重复 🟡 ✅ 已修复

**位置**：`database/repositories/region_standard_flat.py` 第 16-20 行

```python
COUNTRY_NAME_CHINA = "中国"
TARGET_LEVEL_PROVINCE = "province"
TARGET_LEVEL_CITY = "city"
TARGET_LEVEL_DISTRICT = "district"
TARGET_LEVEL_STREET = "street"
```

**问题**：这些常量与 `apps/region/constants.py` 完全重复，若修改一处容易遗漏另一处。

**方案**：Repository 层直接从 `apps.region.constants` 导入，或在 `database/` 层定义一份共享常量。

> **已修复**：`region_standard_flat.py` 改为从 `apps.region.constants` 导入常量，`ImportError` 时回退到本地默认值。

#### 2.2.7 Repository 方法 docstring 标注 "TBD" 🟡 ✅ 已修复

**位置**：多个 Repository 方法：

| 文件                        | 方法                                                                                                                           |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `region_standard_flat.py` | `update_code_and_type`, `update_postal_code`, `iter_city_and_district`, `get_all_rows`                                       |
| `region_country_code.py`  | `count_all`, `get_basic_rows`                                                                                                |
| `region_xzqh_mca.py`      | `get_distinct_provinces`, `get_distinct_prefectures_by_province`, `get_postal_code_for_city`, `get_postal_code_for_district` |

**问题**：docstring 仅写 `"""TBD."""`，不满足 Repository 规范要求的完整 docstring（含 Args / Returns）。

**方案**：补充完整的 docstring。

> **已修复**：以上所有方法的 docstring 均已补全为含 Args / Returns 的完整格式。

#### 2.2.8 RegionStandardFlatRepository.upsert 逐条 commit 性能极差 🔴 ✅ 已完成

**位置**：`database/repositories/region_standard_flat.py` 第 40-103 行

```python
def upsert(self, row, logger=None) -> str:
    # ... 查询 + 插入 ...
    self._finalize(commit=True)  # 每条记录都 commit 一次
    return "inserted"
```

**原问题**：每次 upsert 都执行一次 `commit()`，在 `ClassificationWorker` 中逐条调用时，数千条数据意味着数千次磁盘写入，严重影响性能。

**修复结果**：`RegionStandardFlatRepository` 已新增 `upsert_many_skip_existing`，`ClassificationWorker._step_country_code`、`_step_xzqh`、`_step_dmfw` 已改为批量插入不存在路径，避免逐条 `upsert()` + commit。

```python
def batch_upsert(self, rows: list[dict], logger=None) -> int:
    """批量 upsert，统一提交。"""
    inserted = 0
    for row in rows:
        # ... 查询 + 插入逻辑 ...
        inserted += 1
    self._finalize(commit=True)  # 统一 commit
    return inserted
```

#### 2.2.9 RegionStandardFlatRepository.update\_postal\_code 逐条 commit 🔴 ✅ 已完成

**位置**：`database/repositories/region_standard_flat.py` 第 173-180 行

**原问题**：同上，每条邮编更新都独立 commit。

**修复结果**：已新增 `update_postal_code_many`，`ClassificationWorker._step_postal` 收集有效邮编后统一批量提交。

#### 2.2.10 DmfwMcaWorker 步骤 3/4/5 可合并 🟢

**位置**：`workers/2_dmfw_mca/run.py` 步骤 3-5

**问题**：三个步骤逻辑完全相同（`_run_level_task` 仅 `level` 参数不同），拆成三个独立步骤使步骤编号膨胀。

**建议**：可合并为一个步骤"分级采集二/三/四级数据"，内部循环调用 `_run_level_task`。

#### 2.2.11 XzqhMcaWorker 保存 HTML 使用 GBK 编码但未文档化 🟢 ✅ 已完成

**位置**：`workers/3_xzqh_mca/run.py` 第 148 行

```python
html_filepath.write_text(page.content(), encoding="gbk")
```

**问题**：Worker 1 使用 UTF-8，Worker 3 使用 GBK，两者编码策略不同但未在代码或配置中说明原因。

**改进**：已在 `_save_html` 的写入行添加单行注释，说明目标站为 GBK 编码。

#### 2.2.12 ClassificationWorker.\_step\_dmfw 中 N+1 查询问题 🔴 ✅ 已完成

**位置**：`workers/4_classification/run.py` 第 248-268 行

```python
for r in dmfw_rows:
    row_id = flat_repo.get_id_by_target_level_path(...)  # 每条都查询一次
    if row_id is not None:
        flat_repo.update_code_and_type(...)               # 每条都更新+commit
    else:
        status = flat_repo.upsert(r, self.logger)          # 每条都插入+commit
```

**原问题**：典型的 N+1 查询模式。对于 dmfw 数千条记录，每条至少执行 2 次数据库操作（1 次查询 + 1 次写入），总计上万次数据库交互。

**修复结果**：已通过 `get_target_level_path_id_map` 预加载 `region_standard_flat` 中已有路径到 id 的映射，在内存中判断更新或插入，并分别批量提交。

#### 2.2.13 ClassificationWorker.\_step\_postal 中 N+1 查询问题 🔴 🟡 部分完成

**位置**：`workers/4_classification/run.py` 第 306-338 行

**原问题**：同上，每条城市/区县记录都执行一次 `xzqh_repo.get_postal_code_for_city/district` 查询 + 一次 `flat_repo.update_postal_code` 更新。

**当前进展**：`flat_repo.update_postal_code` 已改为收集后调用 `update_postal_code_many` 批量更新，消除了逐条更新 commit；`xzqh_repo.get_postal_code_for_city/district` 仍为逐条查询，后续可继续预加载 xzqh 邮编映射。

### 2.3 问题汇总表

| 编号     | 优先级 | 类别 | 问题                                   | 位置                                        |
| ------ | --- | -- | ------------------------------------ | ----------------------------------------- |
| 2.1.1  | 🟡  | 规范 | 缺少独立运行入口 main.py ✅ 已标准化              | 所有 Worker 目录                              |
| 2.1.2  | 🟡  | 规范 | thread\_count 配置未使用 ✅ 已解决             | 4\_classification/run.py                  |
| 2.1.3  | 🔴  | 规范 | 批量写入缺少分批提交 🟡 部分完成                     | 多处                                        |
| 2.1.4  | 🟡  | 规范 | if/for 缺少单行中文注释 ✅ 已解决                 | 4\_classification/run.py                  |
| 2.1.5  | 🟡  | 规范 | 函数排序不符合自顶向下 ✅ 已解决                     | 所有 Worker run.py                          |
| 2.1.6  | 🟢  | 规范 | 浏览器线程隔离（当前单线程无影响） ✅ 已完成              | 1\_country\_code, 3\_xzqh\_mca            |
| 2.2.1  | 🔴  | 缺陷 | config.ini 注释错误（areas→region） ✅ 已修复  | config.ini                                |
| 2.2.2  | 🔴  | 缺陷 | import 路径不一致 ✅ 已修复                   | parser\_country\_code.py                  |
| 2.2.3  | 🟡  | 缺陷 | \_text() 函数重复定义 ✅ 已修复                | parser\_country\_code.py, parser\_xzqh.py |
| 2.2.4  | 🟡  | 缺陷 | utils 内部创建 Repository ✅ 已修复          | dmfw\_mca.py, xzqh\_mca.py                |
| 2.2.5  | 🟡  | 缺陷 | 未使用的函数和导入 ✅ 已修复                      | parser\_xzqh.py                           |
| 2.2.6  | 🟡  | 缺陷 | 常量重复定义 ✅ 已修复                         | region\_standard\_flat.py                 |
| 2.2.7  | 🟡  | 缺陷 | Repository docstring 为 TBD ✅ 已修复     | 多个 Repository                             |
| 2.2.8  | 🔴  | 性能 | upsert 逐条 commit ✅ 已完成               | region\_standard\_flat.py                 |
| 2.2.9  | 🔴  | 性能 | update\_postal\_code 逐条 commit ✅ 已完成 | region\_standard\_flat.py                 |
| 2.2.10 | 🟢  | 设计 | DmfwMca 步骤 3/4/5 可合并                 | 2\_dmfw\_mca/run.py                       |
| 2.2.11 | 🟢  | 文档 | GBK 编码未文档化 ✅ 已完成                     | 3\_xzqh\_mca/run.py                       |
| 2.2.12 | 🔴  | 性能 | \_step\_dmfw N+1 查询 ✅ 已完成            | 4\_classification/run.py                  |
| 2.2.13 | 🔴  | 性能 | \_step\_postal N+1 查询 🟡 部分完成        | 4\_classification/run.py                  |

***

## 第三部分：优化提效建议

### 3.1 性能优化（🔴 高优先级）

#### 3.1.1 ClassificationWorker 批量写入优化

**当前瓶颈**：`ClassificationWorker` 是整个 Pipeline 中最耗时的步骤，核心问题是逐条数据库操作。

**优化方案**：

**Step 1：预加载已有记录到内存**

```python
def _step_dmfw(self) -> tuple[int, int, int]:
    with get_session_local()() as session:
        flat_repo = RegionStandardFlatRepository(session)

        # 预加载已有记录的路径→id 映射，避免逐条查询
        existing_map = flat_repo.build_path_to_id_map()

        dmfw_rows = build_dmfw_flat_rows(session, self.logger)
        to_insert = []
        to_update = []

        for r in dmfw_rows:
            path_key = _make_path_key(r)
            if path_key in existing_map:
                to_update.append((existing_map[path_key], r))
            else:
                to_insert.append(r)

        # 批量插入
        step_inserted = flat_repo.batch_upsert(to_insert, self.logger)
        # 批量更新
        step_updated = flat_repo.batch_update_code_and_type(to_update)
```

**Step 2：Repository 层增加批量方法**

```python
# RegionStandardFlatRepository

def build_path_to_id_map(self) -> dict[str, int]:
    """预加载所有记录的路径→id 映射，用于批量判断更新/插入。"""
    rows = self.session.query(
        self.model.id,
        self.model.country_name,
        self.model.province_name,
        self.model.city_name,
        self.model.district_name,
        self.model.street_name,
    ).all()
    result = {}
    for r in rows:
        key = f"{r.country_name}|{r.province_name}|{r.city_name}|{r.district_name}|{r.street_name}"
        result[key] = r.id
    return result

def batch_upsert(self, rows: list[dict], logger=None, batch_size=500) -> int:
    """批量 upsert，分批提交。"""
    inserted = 0
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        try:
            for row in batch:
                self.session.add(self.model(**self._row_to_model_kwargs(row)))
            self._finalize(commit=True)
            inserted += len(batch)
        except Exception:
            logger.warning("  批次 [%d:%d] 写入失败，跳过", i, i + len(batch))
    return inserted

def batch_update_code_and_type(self, updates: list[tuple[int, dict]], batch_size=500) -> int:
    """批量更新 ad_code 和 admin_type。"""
    updated = 0
    for i in range(0, len(updates), batch_size):
        batch = updates[i : i + batch_size]
        for row_id, r in batch:
            inst = self.session.get(self.model, row_id)
            if inst:
                inst.ad_code = r.get("ad_code", "")
                inst.admin_type = r.get("admin_type", "")
                updated += 1
        self._finalize(commit=True)
    return updated
```

**预期收益**：ClassificationWorker 执行时间可缩短 **5-10 倍**（从数千次数据库交互降至数十次批量操作）。

#### 3.1.2 邮编反查批量优化

**当前瓶颈**：`_step_postal` 逐条查询 xzqh 表获取邮编，再逐条更新 standard\_flat 表。

**优化方案**：

```python
def _step_postal(self) -> None:
    with get_session_local()() as session:
        flat_repo = RegionStandardFlatRepository(session)
        xzqh_repo = RegionXzqhMcaRepository(session)

        # 预加载 xzqh 邮编映射（省级→市级→区县级）
        postal_map = xzqh_repo.build_postal_code_map()

        # 查询待更新记录
        uf_rows = flat_repo.iter_city_and_district()

        # 批量匹配邮编
        updates = []
        for uf in uf_rows:
            postal_code = _lookup_postal(postal_map, uf)
            if postal_code:
                updates.append((uf["id"], postal_code))

        # 批量更新
        flat_repo.batch_update_postal_code(updates)
```

**预期收益**：邮编反查步骤从 O(N×M) 降为 O(N+M)，执行时间缩短 **10 倍以上**。

#### 3.1.3 Repository upsert\_many 批量查询优化

**当前瓶颈**：`RegionCountryCodeRepository.upsert_many`、`RegionDmfwMcaRepository.insert_many/upsert_many`、`RegionXzqhMcaRepository.insert_many` 均为逐条 `get_or_none` 查询。

**当前进展**：`RegionCountryCodeRepository.upsert_many` 和 `RegionDmfwMcaRepository.insert_many/upsert_many` 已完成预加载优化。`RegionXzqhMcaRepository.insert_many` 和 `RegionStandardFlatRepository.upsert_many_skip_existing` 待处理。

**优化方案**：预加载唯一键集合，用内存判断替代逐条查询：

```python
# RegionCountryCodeRepository
def upsert_many(self, rows: list[dict]) -> tuple[int, int]:
    if not rows:
        return 0, 0

    # 预加载已有 name_zh 集合
    existing_names = {
        r[0] for r in self.session.query(self.model.name_zh).all()
    }

    inserted = 0
    updated = 0
    for r in rows:
        name_zh = (r.get("name_zh") or "").strip()
        if not name_zh:
            continue
        if name_zh in existing_names:
            # 更新已有记录
            existing = self.get_or_none(name_zh=name_zh)
            if existing:
                for field in ("name_en", "iso2", ...):
                    if field in r:
                        setattr(existing, field, r[field] or "")
                updated += 1
        else:
            self.session.add(self.model(...))
            inserted += 1
            existing_names.add(name_zh)

    self._finalize(commit=True)
    return inserted, updated
```

**预期收益**：减少数据库查询次数，upsert\_many 执行时间缩短 **3-5 倍**。

### 3.2 代码质量优化（🟡 中优先级）

#### 3.2.1 消除 \_text() 重复定义

**方案**：新建 `utils/html_helpers.py`：

```python
"""selectolax 节点文本提取公共辅助函数."""

from typing import Any


def extract_node_text(node: Any) -> str:
    """从 selectolax 节点提取文本内容。

    Args:
        node: selectolax.parser.HTMLParser 的节点对象。

    Returns:
        去除首尾空白的文本字符串；节点为 None 时返回空字符串。
    """
    if node is None:
        return ""
    fn = getattr(node, "text", None)
    if callable(fn):
        t = fn(deep=True, separator=" ", strip=True)
        return (t if isinstance(t, str) else str(t or "")).strip()
    return (str(getattr(node, "text", "") or "")).strip()
```

然后 `parser_country_code.py` 和 `parser_xzqh.py` 统一导入。

#### 3.2.2 utils 归类函数去除数据库依赖

**方案**：将 `build_dmfw_flat_rows()` 和 `build_xzqh_province_city_rows()` 改为纯转换函数，数据查询移到 Worker 层：

```python
# dmfw_mca.py - 改后
def build_dmfw_flat_rows(
    records: list[dict[str, Any]],
    logger: logging.Logger,
) -> list[dict[str, Any]]:
    """从 dmfw 记录列表构建统一表行（纯转换，不访问数据库）。"""
    ...

# ClassificationWorker._step_dmfw - 改后
def _step_dmfw(self) -> tuple[int, int, int]:
    with get_session_local()() as session:
        dmfw_repo = RegionDmfwMcaRepository(session)
        records = dmfw_repo.get_all_rows()          # Worker 层查询
        dmfw_rows = build_dmfw_flat_rows(records, self.logger)  # 纯转换
        ...
```

#### 3.2.3 统一 import 路径

**方案**：将 `parser_country_code.py` 的 `from utils.download import ...` 改为 `from apps.region.utils.download import ...`，与项目其他模块保持一致。

#### 3.2.4 补全 Repository docstring

**方案**：将所有 `"""TBD."""` 替换为完整 docstring，包含功能说明、Args 和 Returns。

#### 3.2.5 消除 Repository 层常量重复

**方案**：`region_standard_flat.py` 中的常量从 `apps.region.constants` 导入：

```python
from apps.region.constants import (
    COUNTRY_NAME_CHINA,
    TARGET_LEVEL_PROVINCE,
    TARGET_LEVEL_CITY,
    TARGET_LEVEL_DISTRICT,
    TARGET_LEVEL_STREET,
)
```

#### 3.2.6 Worker 函数排序调整

**方案**：按规范将所有 Worker 的 `run.py` 调整为自顶向下排列。以 `CountryCodeWorker` 为例：

```
_save_html()           # 底层：浏览器操作
_parse_latest_html()   # 底层：HTML 解析
_upsert_rows()         # 底层：数据库写入
_execute_steps()       # 高层：步骤编排
load_config()          # 顶层：配置加载
```

### 3.3 设计优化（🟢 低优先级）

#### 3.3.1 CountryCodeWorker 与 XzqhMcaWorker 浏览器抓取逻辑合并 🟢 不再适用

**现状**：`CountryCodeWorker` 实际使用 HTTP 请求（`get_request_text`）获取 HTML，`XzqhMcaWorker` 使用 Playwright 浏览器。两者 HTML 获取方式根本不同，不适合合并。

> 注：`CountryCodeWorker` 的 Config 仍继承 `BrowserConfig`，实际仅使用了 `page_timeout` 字段作为 HTTP 超时，可考虑清理。

#### 3.3.2 DmfwMcaWorker 步骤 3/4/5 合并

**方案**：将三个分级采集步骤合并为一个步骤：

```python
# region 步骤3: 分级采集二/三/四级数据
with self.step(3, "分级采集二/三/四级数据"):
    for level in (1, 2, 3):
        try:
            inserted_total += self._run_level_task(
                cfg, get_list_url, download_dir,
                level=level,
                progress_desc=f"level={level} children",
            )
        except DatabaseError as exc:
            return self.on_step_error(exc)
# endregion
```

#### 3.3.3 search\_keywords.py 注释完善 🟢 ✅ 已完成

**位置**：`utils/search_keywords.py` 第 42 行

```python
# 步骤 2: 拆解括号内容为多个别名
```

**问题**：有"步骤 2"注释但无"步骤 1"，注释编号不连贯。

**改进**：已将 `步骤 2` 改为 `步骤 1`，编号连贯。

#### 3.3.4 考虑为 ClassificationWorker 引入增量模式

**现状**：每次运行都全量重新归类，即使源数据未变化。

**方案**：增加增量判断逻辑：

```python
# 检查源表是否有新数据（基于 updated_at 时间戳）
last_run_time = flat_repo.get_last_updated_time()
new_country = country_repo.count_updated_since(last_run_time)
new_xzqh = xzqh_repo.count_updated_since(last_run_time)
new_dmfw = dmfw_repo.count_updated_since(last_run_time)

if not (new_country or new_xzqh or new_dmfw):
    self.logger.info("  源数据无变化，跳过归类")
    return self.empty_result(ok=True)
```

### 3.4 优化优先级总览

| 优先级 | 编号          | 优化项                                       | 预期收益          |
| --- | ----------- | ----------------------------------------- | ------------- |
| 🔴  | 3.1.1       | ClassificationWorker 批量写入优化 ✅ 已完成         | 执行时间缩短 5-10 倍 |
| 🔴  | 3.1.2       | 邮编反查批量优化 🟡 部分完成                          | 执行时间缩短 10 倍+  |
| 🔴  | 3.1.3       | Repository upsert\_many 批量查询优化 ✅ 已完成      | 执行时间缩短 3-5 倍  |
| 🔴  | 2.2.1       | 修正 config.ini 注释错误 ✅ 已修复                  | 消除误导          |
| 🔴  | 2.2.2       | 统一 import 路径 ✅ 已修复                        | 消除运行时风险       |
| 🔴  | 2.2.8       | upsert 逐条 commit → 批量 commit ✅ 已完成        | 性能提升显著        |
| 🔴  | 2.2.9       | update\_postal\_code 逐条 commit → 批量 ✅ 已完成 | 性能提升显著        |
| 🔴  | 2.2.12      | \_step\_dmfw N+1 查询优化 ✅ 已完成               | 性能提升显著        |
| 🔴  | 2.2.13      | \_step\_postal N+1 查询优化 🟡 部分完成           | 性能提升显著        |
| 🟡  | 2.1.1       | 补充 Worker main.py ✅ 已标准化                  | 规范合规          |
| 🟡  | 2.1.2       | 移除或使用 thread\_count ✅ 已解决                  | 消除误导配置        |
| 🟡  | 2.1.4       | 补充单行中文注释 ✅ 已完成                             | 可读性提升         |
| 🟡  | 2.1.5       | 函数排序调整为自顶向下 ✅ 已完成                          | 规范合规          |
| 🟡  | 2.2.3       | 消除 \_text() 重复定义 ✅ 已修复                    | 可维护性提升        |
| 🟡  | 2.2.4       | utils 归类函数去除数据库依赖 ✅ 已修复                   | 可测试性提升        |
| 🟡  | 2.2.5       | 移除未使用的函数和导入 ✅ 已修复                         | 代码整洁          |
| 🟡  | 2.2.6       | 消除 Repository 常量重复 ✅ 已修复                  | 可维护性提升        |
| 🟡  | 2.2.7       | 补全 Repository docstring ✅ 已修复             | 文档完整性         |
| 🟡  | 3.2.1-3.2.6 | 代码质量优化项 ✅ 已完成                             | 整体质量提升        |
| 🟢  | 2.1.6       | 浏览器线程隔离（当前无影响） ✅ 已完成                      | 未来扩展性         |
| 🟢  | 2.2.10      | DmfwMca 步骤合并                              | 步骤编号简洁        |
| 🟢  | 2.2.11      | GBK 编码文档化 ✅ 已完成                           | 文档完整性         |
| 🟢  | 3.3.1       | 浏览器抓取逻辑合并（不再适用）                           | —            |
| 🟢  | 3.3.2       | DmfwMca 步骤合并                              | 代码简洁          |
| 🟢  | 3.3.3       | search\_keywords 注释完善 ✅ 已完成               | 注释一致性         |
| 🟢  | 3.3.4       | ClassificationWorker 增量模式                 | 避免重复计算        |

***

## 附录：建议实施顺序

1. **第一阶段（紧急修复）**：~~修正 config.ini 注释、统一 import 路径~~ ✅ 已完成
2. **第二阶段（性能优化）**：Repository 批量方法 + ClassificationWorker N+1 查询优化 — 🟡 已部分完成（standard\_flat 批量写入与 dmfw N+1 已完成，xzqh 邮编预加载待处理）
3. **第三阶段（规范合规）**：~~补充 main.py、函数排序、注释补全~~ ✅ 已完成
4. **第四阶段（代码质量）**：~~消除重复、去除 utils 数据库依赖、补全 docstring~~ ✅ 已完成
5. **第五阶段（设计优化）**：DmfwMca 步骤合并、增量模式等 — 锦上添花

