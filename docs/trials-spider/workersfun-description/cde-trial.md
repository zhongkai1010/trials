# CDE 临床试验数据采集 — 功能说明书

---

## 一、总览

### 1.1 项目定位

CDE（国家药品监督管理局药品审评中心）临床试验数据采集系统，目标网站为 `http://www.chinadrugtrials.org.cn/clinicaltrials.searchlistdetail.dhtml`。系统通过 Playwright 浏览器自动化采集列表页和详情页数据，解析 HTML 入库，提取机构、研究者、申办方、药物、伦理委员会等关联数据，并支持增量更新、归档和变更比对。

### 1.2 Worker 执行流水线

```
main.py 入口
  │
  ├── 1_scraper          数据抓取（列表页直接解析，批量写入 cde_trials）
  ├── 2_update           滚动更新（增量下载详情页 HTML 到 download_dir）
  ├── 3_erratum          勘误处理（补下载缺失的 HTML 文件）
  ├── 4_parser           数据解析（解析 download_dir HTML，写入 cde_trials）
  ├── 5_institution      机构提取（从 cde_trials 提取写入 cde_trials_institutions）
  ├── 6_investigator     研究者提取（从 cde_trials 提取写入 cde_trials_investigators）
  ├── 7_sponsor          申办方提取（从 cde_trials 提取写入 cde_trials_sponsors）
  ├── 8_drug             药物信息提取（展开 JSON 数组写入 cde_trials_drug）
  ├── 9_ethics           伦理委员会提取（展开 JSON 数组写入 cde_trials_ethics）
  ├── 11_unregister      注销记录检测（对比 HTML 文件存在性，标记 delete_status）
  ├── 12_archive         数据归档（复制 HTML 到 save_dir/all，打包 zip，清理 download_dir）
  └── 13_compare         数据比对（相邻日期 zip 差异检测，写入 cde_trials_change_logs）
```

**Worker 总数**：12 个（scraper/update/erratum/unregister 为 asyncio + Playwright 模式；parser/institution/investigator/sponsor/drug/ethics/compare 为多线程模式；archive 为单线程同步）。

### 1.3 数据库表结构

```
cde_trials（主表 — 临床试验基础数据）
    │
    ├── cde_trials_institutions（试验机构表）
    │       关联键：registration_number
    │
    ├── cde_trials_investigators（研究者表）
    │       关联键：registration_number
    │
    ├── cde_trials_sponsors（申办方表）
    │       关联键：registration_number
    │
    ├── cde_trials_drug（试验药物明细表）
    │       关联键：registration_number
    │
    ├── cde_trials_ethics（伦理委员会表）
    │       关联键：registration_number
    │
    └── cde_trials_change_logs（变更日志表）
            关联键：registration_number
```

**主表核心字段**（`cde_trials`）：
- `registration_number`：登记号（唯一键）
- `is_parsed`：解析状态（0=未解析，1=已解析），由 scraper 和 parser 写入
- `test_drug`：试验药物信息（JSON 文本，Worker 8 解析来源）
- `ethics_committee_info`：伦理委员会信息（JSON 文本，Worker 9 解析来源）
- `delete_status`：注销状态（1=存在，2=已删除），由 Worker 11 更新

**子表核心字段**：
- `cde_trials_institutions`：`registration_number`、`institution_name`、`province`、`city`
- `cde_trials_investigators`：`registration_number`、`investigator_name`、`title`、`institution`
- `cde_trials_sponsors`：`registration_number`、`sponsor_name`、`contact_name`、`contact_phone`、`contact_email`
- `cde_trials_drug`：`registration_number`、`generic_name_cn`、`generic_name_en`、`product_name`、`dosage_form`、`specification`、`dosage_usage`、`treatment_duration`
- `cde_trials_ethics`：`registration_number`、`ethics_name`、`review_conclusion`、`approval_date`
- `cde_trials_change_logs`：`registration_number`、`field_name`、`old_value`、`new_value`、`compare_date`

### 1.4 配置文件结构

配置文件：[config.ini](file:///d:/projects/trials/trials-spider/apps/cde_trial/config.ini)

| 节名 | 用途 |
|------|------|
| `[main]` | 应用名称、前缀 |
| `[log]` | 日志级别、目录、文件、编码 |
| `[browser]` | Playwright 浏览器配置（headless、timeout、viewport、UA 等） |
| `[database]` | SQLite 路径、WAL 模式、超时 |
| `[cde]` | 公共配置（target_url、download_dir、save_dir、status_file） |
| `[scraper]` ~ `[compare]` | 各 Worker 配置（enabled、thread_count、batch_size 等） |

### 1.5 运行方式

```bash
cd apps/cde_trial
python main.py                       # 执行完整流水线（12 个 Worker）
python -m workers.1_scraper          # 单独运行抓取
python -m workers.4_parser           # 单独运行解析
python -m workers.5_institution      # 单独运行机构提取
python -m workers.8_drug             # 单独运行药物提取
python -m workers.12_archive         # 单独运行归档
python -m workers.13_compare         # 单独运行数据比对
```

### 1.6 状态文件 `status.json`

位于 `download_dir/status.json`，记录以下关键字段：

| 字段 | 含义 | 作用 |
|------|------|------|
| `total_items` | 网站总记录数 | 确定抓取范围和文件命名 |
| `last_updated_count` | 已滚动下载到第几条 | 增量续拉的进度指针；为 0 时表示一轮完成 |
| `compare` | 已完成比对的日期对列表 | 幂等，避免重复比对 |

---

## 二、Worker 详细步骤

### 2.1 Worker 1：scraper — 数据抓取

**文件**：[1_scraper/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/1_scraper/run.py)
**功能**：通过 Playwright 浏览器自动化抓取 CDE 列表页，逐页获取列表 HTML，解析后直接批量写入 `cde_trials`。

**Config 配置项**：`ScraperConfig`，继承 `DatabaseConfig`，使用 `[scraper]`+`[cde]`+`[database]` 节。关键字段：`target_url`（列表页 URL）、`thread_count`（并发协程数，默认 10）、`db_batch_size`（批量提交条数，默认 100）、`max_quantity`（最大处理页数，-1=自动获取全量，当前配置 500）、`max_refresh_retries`（单页刷新重试次数，默认 5）。

**执行步骤**：

| 步骤 | 名称 | 详细操作 |
|------|------|---------|
| 1 | 加载配置和初始化 | 调用 `load_config_safe()` 读取 `[scraper]`+`[cde]`+`[database]` 各节；初始化数据库连接。 |
| 2 | 确定处理范围 | 若 `max_quantity=-1`：通过 Playwright 打开列表页，解析页面中的总记录数作为 `total_items`；否则使用 `max_quantity` 的值。 |
| 3 | 任务分配 | 将 `[1, total_items]` 按 `thread_count` 切分为多个页码区间，每个区间分配一个 asyncio 协程。 |
| 4 | 并发抓取 | 使用 `asyncio.gather` 启动多个协程，每个协程独立创建 Playwright 浏览器实例，逐页跳转并抓取列表 HTML，调用 `parse_from_html()` 解析为结构化数据，设置 `is_parsed=1`，存入缓冲区，达 `db_batch_size` 后通过 `asyncio.Lock` 串行化批量 upsert 到 `cde_trials`。 |
| 5 | 结果汇总 | 汇总各协程的处理数、成功数、失败数，输出成功率。 |

**单协程内部逻辑**：
```
1. 创建独立浏览器实例 (create_browser)
2. 打开列表页 (create_context_and_goto)
3. 逐页循环：
   a. fetch_single_page_content(page, page_num) → (注册号, 总记录数, 序号, HTML)
   b. parse_from_html(html) → 结构化 dict
   c. 设置 is_parsed=1
   d. 加入 data_buffer
   e. 若 buffer 达到 db_batch_size → 通过 asyncio.Lock 批量写库 → 清空 buffer
4. 尾批提交（buffer 中剩余数据）
5. 关闭浏览器
```

---

### 2.2 Worker 2：update — 滚动更新

**文件**：[2_update/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/2_update/run.py)
**功能**：从列表页增量下载新增的临床试验详情页 HTML，保存到 `download_dir`，支持断点续传。

**Config 配置项**：`UpdateConfig`，继承 `DatabaseConfig`，使用 `[update]`+`[cde]`+`[database]` 节。关键字段：`thread_count`（并发协程数，默认 10）、`max_quantity`（单批最大下载量，-1=全量，当前配置 -1）、`file_batch_size`（文件批量写入阈值，默认 100）、`max_refresh_retries`（默认 5）、`max_errors`（连续错误数上限触发浏览器重启，默认 20）、`max_browser_restarts`（浏览器最大重启次数，默认 3）。

**执行步骤**：

| 步骤 | 名称 | 详细操作 |
|------|------|---------|
| 1 | 加载配置和初始化 | 调用 `load_config_safe()` 读取 `[update]`+`[cde]`+`[database]` 各节。 |
| 2 | 获取总记录数 | 通过 Playwright 打开列表页获取当前网站总记录数 `total_items`；若网站获取失败则回退到 `status.json` 缓存值；成功则更新 `status.json` 中的 `total_items`。 |
| 3 | 获取最后更新记录个数 | 从 `status.json` 读取 `last_updated_count`；若 `max_quantity=-1`（全量模式）则忽略并置为 0；若 `last_updated_count > total_items` 则裁切为 `total_items`；计算 `total_items_delta = total_items - cached_total_items`，用于映射 gotopage 偏移。 |
| 4 | 计算需要处理的个数 | `need_download = total_items - last_updated_count`；若 `need_download <= 0` 则置 `last_updated_count=0` 并跳过；若 `max_quantity > 0` 且 `need_download > max_quantity` 则截断为 `max_quantity`。 |
| 5 | 计算处理范围 | `start_page = last_updated_count + 1`，`end_page = last_updated_count + need_download`；实际网站 gotopage 序号 = 进度坐标 + `gotopage_offset`。 |
| 6 | 任务分配 | 将 `[start_page, end_page]` 按 `thread_count` 切分。 |
| 7 | 并发下载 | 每个协程独立浏览器，逐页跳转获取详情页 HTML，按 `{total_items}-{序号}-{注册号}.html` 命名落盘；连续错误达 `max_errors` 后重启浏览器，超过 `max_browser_restarts` 则放弃该分片。 |
| 8 | 更新状态文件 | 将 `last_updated_count += total_success` 写入 `status.json`；若全量模式或已覆盖全量则置 0。 |
| 9 | 结果汇总 | 输出成功数、失败数、成功率。 |

**文件名规范**：`{total_items}-{序号}-{注册号}.html`，其中 `total_items` 为快照版本号，`序号` 为进度坐标，`注册号` 为 CDE 登记号。

**增量模式示例**（`max_quantity=8000`，总记录 33381）：
- 第一轮：1-8000，`last_updated_count=8000`
- 第二轮：8001-16000，`last_updated_count=16000`
- … 直至覆盖总量后 `last_updated_count=0`

---

### 2.3 Worker 3：erratum — 勘误处理

**文件**：[3_erratum/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/3_erratum/run.py)
**功能**：检测 `download_dir` 中缺失的页码，补充下载缺失的 HTML 文件。

**Config 配置项**：`ErratumConfig`，继承 `DatabaseConfig`，使用 `[erratum]`+`[cde]`+`[database]` 节。关键字段：`enabled`（默认 true）、`max_refresh_retries`（默认 5）。

**执行步骤**：

| 步骤 | 名称 | 详细操作 |
|------|------|---------|
| 1 | 加载配置 | 调用 `load_config_safe()` 读取各节；若 `enabled=false` 则跳过。 |
| 2 | 获取总记录数 | 从网站获取 `total_items`，失败则回退 `status.json` 缓存。 |
| 3 | 计算缺失页码 | 遍历 `download_dir/*.html`，解析文件名中的序号，构建已存在页码集合；`缺失页码 = {1..total_items} - 已存在页码`。 |
| 4 | 下载缺失页 | 打开 Playwright 浏览器，遍历缺失页码列表，逐个 `fetch_single_page_content` 并写入 `download_dir`。 |
| 5 | 结果汇总 | 输出成功/失败数。 |

---

### 2.4 Worker 4：parser — 数据解析

**文件**：[4_parser/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/4_parser/run.py)
**功能**：解析 `download_dir` 下所有 HTML 文件为结构化数据，写入 `cde_trials`。

**Config 配置项**：`ParserConfig`，继承 `DatabaseConfig`，使用 `[parser]`+`[cde]`+`[database]` 节。关键字段：`thread_count`（并发线程数，默认 20）、`db_batch_size`（默认 100）、`file_batch_size`（默认 100）。

**执行步骤**：

| 步骤 | 名称 | 详细操作 |
|------|------|---------|
| 1 | 加载配置 | 调用 `load_config_safe()` 读取各节。 |
| 2 | 判断前置条件 | 从 `status.json` 读取 `last_updated_count`；若为 None 或 ≠0 则跳过（表示 update 尚未完成本轮下载）。 |
| 3 | 任务分配 | 列出 `download_dir` 下所有 HTML 文件，按 `thread_count` 切分索引区间。 |
| 4 | 并发解析 | 每个线程：先批量读取文件内容（`file_batch_size`），再逐文件调用 `parse_from_html` 解析 → 校验注册号非空 → 设置 `is_parsed=1` → 加入缓冲区 → 达 `db_batch_size` 后批量 upsert 到 `cde_trials`。 |
| 5 | 汇总结果 | 汇总各线程的成功/失败数，输出成功率。 |

---

### 2.5 Worker 5：institution — 机构提取

**文件**：[5_institution/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/5_institution/run.py)
**功能**：从 `cde_trials` 已解析记录中提取试验机构信息，写入 `cde_trials_institutions`。

**Config 配置项**：`InstitutionConfig`，继承 `DatabaseConfig`，使用 `[institution]`+`[database]` 节。关键字段：`batch_size`（批量提交条数，默认 100）。

**执行步骤**：

| 步骤 | 名称 | 详细操作 |
|------|------|---------|
| 1 | 加载配置和初始化 | 调用 `load_config_safe()` 读取各节。 |
| 2 | 统计记录 | 查询已解析记录总数，为 0 则跳过。 |
| 3 | 确定范围 | 单线程处理全部记录 `[0, total-1]`。 |
| 4 | 提取机构 | 从 `cde_trials` 分批读取 `registration_number`、`principal_investigator_info`、`participating_institutions_info` 等 9 个字段；逐条调用 `extract_institutions()` 解析机构列表；每个机构调用 `upsert_record` 写入 `cde_trials_institutions`；每 `batch_size` 条试验记录提交一次事务；失败时 rollback 当前试验并继续。 |
| 5 | 汇总结果 | 输出成功/失败数。 |

---

### 2.6 Worker 6：investigator — 研究者提取

**文件**：[6_investigator/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/6_investigator/run.py)
**功能**：从 `cde_trials` 已解析记录中提取研究者信息，写入 `cde_trials_investigators`。

**Config 配置项**：`InvestigatorConfig`，继承 `DatabaseConfig`，使用 `[investigator]`+`[database]` 节。关键字段：`batch_size`（默认 100）。

**执行步骤**：与 Worker 5 结构一致，单线程执行。区别在于：
- 读取字段集不同（`registration_number`、`principal_investigator_info`、`participating_institutions_info` 等 9 个字段）
- 调用 `extract_investigators()` 而非 `extract_institutions()`
- 写入 `cde_trials_investigators` 表

---

### 2.7 Worker 7：sponsor — 申办方提取

**文件**：[7_sponsor/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/7_sponsor/run.py)
**功能**：从 `cde_trials` 已解析记录中提取申办方信息，写入 `cde_trials_sponsors`。

**Config 配置项**：`SponsorConfig`，继承 `DatabaseConfig`，使用 `[sponsor]`+`[database]` 节。关键字段：`batch_size`（默认 100）。

**执行步骤**：与 Worker 5 结构一致，单线程执行。区别在于：
- 读取字段集：`registration_number`、`applicant_name`、`contact_name`、`contact_landline`、`contact_mobile`、`contact_email`、`contact_address`、`contact_zip_code` 等 13 个字段
- 调用 `extract_sponsors()`
- 写入 `cde_trials_sponsors` 表

---

### 2.8 Worker 8：drug — 药物信息提取

**文件**：[8_drug/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/8_drug/run.py)
**功能**：从 `cde_trials` 已解析记录的 `test_drug` JSON 字段中展开提取药物明细，写入 `cde_trials_drug`。

**Config 配置项**：`DrugConfig`，继承 `DatabaseConfig`，使用 `[drug]`+`[database]` 节。关键字段：`batch_size`（默认 100）。

**执行步骤**：

| 步骤 | 名称 | 详细操作 |
|------|------|---------|
| 1 | 加载配置和初始化 | 调用 `load_config_safe()` 读取各节。 |
| 2 | 统计记录 | 查询已解析记录总数，为 0 则跳过。 |
| 3 | 确定范围 | 单线程处理全部记录。 |
| 4 | 提取药物 | 从 `cde_trials` 分批读取 `registration_number`、`drug_name`、`drug_type`、`indication`、`test_drug`；逐条：`load_test_drug_items(test_drug)` 解析 JSON 数组 → 每个 item 调用 `parse_test_drug_name`（提取通用名中/英、商品名）和 `parse_test_drug_usage`（提取剂型、规格、用法用量、疗程）→ 写入 `cde_trials_drug`；每 `batch_size` 条试验提交一次。 |
| 5 | 汇总结果 | 输出成功试验数、失败试验数、写入药物明细行数。 |

**JSON 解析逻辑**：
```
test_drug (JSON string) → JSON.parse → 数组
  每个元素: { name, usage }
    name → parse_test_drug_name() → { generic_name_cn, generic_name_en, product_name }
    usage → parse_test_drug_usage() → { dosage_form, specification, dosage_usage, treatment_duration }
```

---

### 2.9 Worker 9：ethics — 伦理委员会信息提取

**文件**：[9_ethics/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/9_ethics/run.py)
**功能**：从 `cde_trials` 已解析记录的 `ethics_committee_info` JSON 字段中提取伦理委员会信息，写入 `cde_trials_ethics`。

**Config 配置项**：`EthicsConfig`，继承 `DatabaseConfig`，使用 `[ethics]`+`[database]` 节。关键字段：`batch_size`（默认 100）。

**执行步骤**：

| 步骤 | 名称 | 详细操作 |
|------|------|---------|
| 1 | 加载配置和初始化 | 调用 `load_config_safe()` 读取各节。 |
| 2 | 统计记录 | 查询已解析记录总数，为 0 则跳过。 |
| 3 | 确定范围 | 单线程处理全部记录。 |
| 4 | 提取伦理 | 读取 `registration_number`、`ethics_committee_info`；`loads_json_array_dict_items()` 解析 JSON → 遍历每一项，提取 `name` / `review_conclusion` / `approval_date` → 写入 `cde_trials_ethics`；空 name 跳过。 |
| 5 | 汇总结果 | 输出成功试验数、失败试验数、写入伦理明细行数。 |

---

### 2.10 Worker 11：unregister — 注销记录检测

**文件**：[11_unregister/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/11_unregister/run.py)
**功能**：检测 `cde_trials` 中每条记录是否在 `download_dir` 存在对应 HTML 文件，更新 `delete_status` 字段。

**Config 配置项**：`UnregisterConfig`，继承 `DatabaseConfig`，使用 `[unregister]`+`[cde]`+`[database]` 节。关键字段：`thread_count`（默认 10）、`batch_size`（默认 100）。

**执行步骤**：

| 步骤 | 名称 | 详细操作 |
|------|------|---------|
| 1 | 加载配置 | 调用 `load_config_safe()` 读取各节。 |
| 2 | 判断前置条件 | 仅当 `status.json` 中 `last_updated_count==0` 时执行。 |
| 3 | 获取全表记录并扫描 download_dir | `list_all_registration_numbers()` 获取所有登记号；`collect_registration_numbers_from_download_dir()` 从 HTML 文件名中提取登记号集合。 |
| 4 | 多线程检测 | 每个线程处理一个登记号区间：内存比对登记号是否在 `download_dir` 登记号集合中 → 存在则 `bulk_update_delete_status(regs, 1)`，不存在则 `bulk_update_delete_status(regs, 2)` → 批量提交。 |
| 5 | 结果汇总 | 输出总记录数、存在数、已删除数、失败数。 |

---

### 2.11 Worker 12：archive — 数据归档

**文件**：[12_archive/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/12_archive/run.py)
**功能**：重置解析状态，将 `download_dir` 下所有 HTML 复制到 `save_dir/all`（以注册号命名），并打包为 `{日期}.zip`，最后清理 `download_dir`。

**Config 配置项**：`ArchiveConfig`，继承 `DatabaseConfig`，使用 `[archive]`+`[cde]`+`[database]` 节。关键字段：`zip_compression`（默认 `stored`）、`zip_backend`（默认 `auto`，自动检测 7z）、`zip_threads`（默认 0，自动）、`zip_delete_workers`（默认 8）。

**执行步骤**：

| 步骤 | 名称 | 详细操作 |
|------|------|---------|
| 1 | 加载配置 | 调用 `load_config_safe()` 读取各节。 |
| 2 | 重置解析状态 | `reset_all_is_parsed()` 将 `cde_trials` 全表 `is_parsed` 置为 0。 |
| 3 | 检查前置条件 | 仅当 `status.json` 中 `last_updated_count == 0`（所有文件已处理完毕）时继续。 |
| 4 | 复制到 all 目录 | 遍历 `download_dir/*.html`，从文件名提取注册号，复制为 `save_dir/all/{注册号}.html`。 |
| 5 | 确定归档日期 | 取当前日期 `YYYYMMDD` 格式。 |
| 6 | 打包 zip + 清理 | 将 `download_dir` 下所有文件打包为 `save_dir/{YYYYMMDD}.zip`（优先 7z，回退 zipfile）；打包成功后并行删除 `download_dir` 中已打包的文件。 |
| 7 | 结果汇总 | 输出复制数、归档文件数、重置记录数。 |

---

### 2.12 Worker 13：compare — 数据比对

**文件**：[13_compare/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/13_compare/run.py)
**功能**：比对 `save_dir` 下相邻日期的 zip 归档中同注册号的 HTML 内容差异，记录变更到 `cde_trials_change_logs`。

**Config 配置项**：`CompareConfig`，继承 `DatabaseConfig`，使用 `[compare]`+`[cde]`+`[database]` 节。关键字段：`thread_count`（默认 20）、`batch_size`（默认 1000）。

**执行步骤**：

| 步骤 | 名称 | 详细操作 |
|------|------|---------|
| 1 | 加载配置 | 调用 `load_config_safe()` 读取各节。 |
| 2 | 读取已比对记录 | 从 `status.json` 读取 `compare` 列表，获取已完成比对的日期对（幂等跳过）。 |
| 3 | 生成待比对对 | `list_date_zip_stems_descending()` 列出 `save_dir` 下所有日期 zip；`adjacent_date_pairs_newer_first()` 生成相邻日期对 `(newer, older)`；过滤掉已完成的对。 |
| 4 | 逐对处理 | 每对：(1) 解压新旧 zip 到临时目录；(2) `build_reg_no_html_path_index()` 索引对比目录的注册号→文件路径；(3) 按 `batch_size` 分批，对齐主目录和对比目录中同注册号的文件；(4) 多线程 `compare_one_registration_pair()` 比对每对文件，有差异时写入 `cde_trials_change_logs`；(5) 将日期对写入 `status.json` 的 `compare` 列表；(6) 清理临时解压目录。 |
| 5 | 结果汇总 | 输出待处理对数、写入变更日志条数、失败对数。 |

---

## 三、总结

### 3.1 流水线依赖关系

```
scraper (1) ──→ update (2) ──→ erratum (3) ──→ parser (4)
                                                    │
          ┌─────────────────────────────────────────┘
          ├── institution (5) ──→ cde_trials_institutions
          ├── investigator (6) → cde_trials_investigators
          ├── sponsor (7) ────→ cde_trials_sponsors
          ├── drug (8) ───────→ cde_trials_drug
          └── ethics (9) ─────→ cde_trials_ethics
                    │
          ┌─────────┘
          ├── unregister (11) ──→ cde_trials.delete_status
          │
          └── archive (12) ──→ save_dir/all/*.html + save_dir/{日期}.zip
                    │
                    └── compare (13) ──→ cde_trials_change_logs
```

- Worker 1（scraper）是数据入口，必须最先执行。
- Worker 2（update）依赖 Worker 1 设定的 `total_items`，通过 `status.json` 断点续传。
- Worker 3（erratum）依赖 Worker 2 的 download_dir，补漏缺失文件。
- Worker 4（parser）依赖 `last_updated_count == 0`（即 update 已完成本轮），解析 HTML 入库。
- Worker 5-9（institution/investigator/sponsor/drug/ethics）依赖 Worker 4 写入的 `is_parsed=1` 记录，可并行执行（但当前 main.py 顺序执行）。
- Worker 11（unregister）依赖 `last_updated_count == 0`，通过文件存在性判断注销状态。
- Worker 12（archive）依赖 `last_updated_count == 0`，归档并清理 download_dir。
- Worker 13（compare）依赖 Worker 12 至少生成 2 个日期 zip，比对相邻版本差异。

### 3.2 技术特征

| 特征 | 说明 |
|------|------|
| 网络请求方式 | Playwright 浏览器自动化（scraper/update/erratum）；无单独 HTTP 请求（内部解析） |
| 数据库 | SQLite（WAL 模式），所有 Worker 共享同一个 `spider-cde-trial.db` |
| 并发模型 | scraper/update/erratum 使用 `asyncio + Playwright` 多协程；parser/compare 使用 `ThreadPoolExecutor` 多线程；提取 Worker 5-9 单线程；archive 单线程同步 |
| 状态持久化 | `status.json` 记录 `total_items`、`last_updated_count`、`compare` 已完成对，支持断点续跑和幂等 |
| SQLite 写锁 | 多线程/协程并发写入时使用 `CDE_TRIAL_DB_WRITE_LOCK` 串行化，避免 `database is locked` |
| 浏览器隔离 | 每个 asyncio 协程独立创建 Playwright 浏览器实例，避免共享状态竞态 |
| 批量写入 | 所有写库操作均采用批量提交，避免逐条 commit 导致的性能问题 |
| 错误处理 | Worker 2 连续错误重启浏览器机制；Worker 5-9 单条记录失败不中断线程，rollback 后继续；整页/整批数据库错误通过 `DatabaseError` 向上抛出 |
| 进度显示 | 多线程 Worker 使用 tqdm 进度条（position 按 thread_id 错开） |

### 3.3 关键业务规则

1. **两种执行场景**：首次全量采集（`max_quantity=-1`）和增量更新（`max_quantity` 有限值），使用同一套 Worker 序列，区别在于配置参数。
2. **文件名编码元数据**：HTML 文件名格式 `{total_items}-{序号}-{注册号}.html`，`total_items` 为快照版本号，供 erratum/archive/unregister 后续使用。
3. **scraper 与 update 分工**：scraper 直接解析列表页入库（`is_parsed=1`）；update 下载详情页 HTML 落盘，由 parser 后续解析入库。两者互补，scraper 保证数据快速入库，update 保证详情页完整存档。
4. **注销检测逻辑**：基于 `download_dir` 中 HTML 文件存在性判断，非物理删除，仅标记 `delete_status=1/2`。
5. **归档幂等**：archive 执行前先 `reset_all_is_parsed()`，确保 parser 可重新解析；zip 打包前检查 `last_updated_count==0`。
6. **比对幂等**：compare 通过 `status.json` 的 `compare` 列表记录已完成日期对，避免重复比对。
7. **JSON 展开**：drug 和 ethics 两个 Worker 从主表 JSON 字段展开数组为明细表，字段名由解析函数确定。

### 3.4 实现注意事项（跨语言重写/回归参考）

| 模块 | 要点 |
|------|------|
| 浏览器自动化 | 使用 Playwright 或等效工具；需设置 headless、UA、viewport、locale、timezone、geolocation；列表页需处理分页跳转和 gotopage 偏移 |
| 状态文件 | JSON 格式 `{total_items, last_updated_count, compare: []}`；位于 download_dir 下；update 累加 last_updated_count，archive 后置 0 |
| 文件命名 | `{total_items}-{序号}-{注册号}.html`，序号从 1 开始；total_items 为快照值，序号对应进度坐标 |
| 分页 | 列表页通过 gotopage 跳转，page_num 从 1 开始；scraper 直接解析列表 HTML，update 跳转详情页 |
| HTML 解析 | `parse_from_html()` 从列表页 HTML 提取结构化字段；`fetch_single_page_content()` 从详情页获取 HTML 和注册号 |
| JSON 解析 | drug 的 `test_drug` 和 ethics 的 `ethics_committee_info` 字段存储 JSON 文本，需解析为结构化数据再写入子表 |
| 多线程写入 | 每个线程独立 SQLite session（连接），避免线程间共享 session；批量写入时控制事务大小 |
| 浏览器重启 | update 中连续错误达 `max_errors` 后重启浏览器，超过 `max_browser_restarts` 放弃当前分片 |
| 归档打包 | 优先使用 7-Zip（`7z.exe`），回退 zipfile；支持 `stored`/`deflated` 等压缩模式；打包后并行删除源文件 |
| 比对 | 解压 zip 到临时目录 → 按注册号对齐文件 → 逐字段比对差异 → 写入变更日志；日期对写入 status.json 实现幂等 |