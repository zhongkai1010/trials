# CFDI Workers 功能说明书

---

## 一、总览

### 1.1 项目定位

CFDI（国家药品监督管理局医疗器械技术审评中心）临床试验机构备案数据采集系统，目标网站为 `https://beian.cfdi.org.cn/CTMDS/pub/PUB010100.do`。系统通过 HTTP POST 接口采集药物和医疗器械机构备案数据，同步专业目录、研究者和监督检查子表，并完成专业与机构维度的统计计算。

### 1.2 Worker 执行流水线

```
main.py 入口
  │
  ├── 1_scraper                  数据抓取（药物+医疗器械，API 批量插入主表）
  ├── 2_unregister               注销记录检测（对比 API 备案号，标记 is_deleted）
  ├── 3_specialty                备案专业目录同步（接口获取 + JSON 回退，写入 cfdi_specialty）
  ├── 4_investigator             研究者数据同步（从主表 JSON 提取写入 cfdi_investigator）
  ├── 5_inspection               监督检查数据同步（从主表 JSON 提取写入 cfdi_inspection）
  ├── 6_institution_statistics   机构统计（重算主表专业数/研究者数）
  └── 7_specialty_statistics     专业统计（重算 cfdi_specialty 六个统计字段）
```

**Worker 总数**：7 个（均为同步 HTTP + SQLite 模式，无浏览器操作）。

### 1.3 数据库表结构

```
cfdi_institution（主表 — 机构备案基础数据）
    │
    ├── cfdi_investigator（研究者/注册专业明细表）
    │       关联键：registration_number
    │
    ├── cfdi_inspection（监督检查信息表）
    │       关联键：registration_number
    │
    └── cfdi_specialty（备案专业目录表）
            关联键：specialty_code（自关联 parent_specialty_code）
```

**主表核心字段**（`cfdi_institution`）：

- `registration_number`：登记号（唯一键）
- `institution_name`：机构名称
- `specialty_count` / `investigator_count`：专业数/研究者数（由 Worker 6 重算）
- `registered_specialty_and_principal_investigator`：注册专业和主要研究者（JSON 文本，Worker 4 解析来源）
- `supervision_inspection_info`：监督检查信息（JSON 文本，Worker 5 解析来源）
- `is_download` / `is_parsed`：处理状态标志位
- `province` / `city` / `district`：省市区（由 Worker 1 插入时根据 address.json 推算）

**子表核心字段**：

- `cfdi_investigator`：`registration_number`、`specialty_name`、`principal_investigator`、`title`、`registration_time`、`is_cancelled`
- `cfdi_inspection`：`registration_number`、`inspection_date`、`inspection_category`、`inspection_result`、`handling_status`
- `cfdi_specialty`：`specialty_code`、`parent_specialty_code`、`specialty_level`、`full_name`、六个统计字段（`institution_count`/`drug_institution_count`/`device_institution_count`/`investigator_count`/`drug_investigator_count`/`device_investigator_count`）

### 1.4 配置文件结构

配置文件：[config.ini](file:///d:/projects/trials/trials-spider/apps/cfdi/config.ini)

| 节名                                   | 用途                                                                |
| -------------------------------------- | ------------------------------------------------------------------- |
| `[main]`                               | 应用名称、前缀                                                      |
| `[log]`                                | 日志级别、目录、文件                                                |
| `[database]`                           | SQLite 路径、WAL 模式、超时                                         |
| `[api]`                                | API URL、重试次数、超时、UA、Referer、请求间隔                      |
| `[drug]`                               | 药物接口分页参数（start_page、page_size）                           |
| `[medical_device]`                     | 医疗器械接口分页参数（start_page、page_size）                       |
| `[cfdi]`                               | 公共配置（max_download_count、download_dir、save_dir、status_file） |
| `[scraper]` ~ `[specialty_statistics]` | 各 Worker 配置（enabled、thread_count 等）                          |

### 1.5 运行方式

```bash
cd apps/cfdi
python main.py              # 执行完整流水线（7 个 Worker）
python -m workers.scraper   # 单独运行某个 Worker
```

---

## 二、Worker 详细步骤

### 2.1 Worker 1：scraper — 数据抓取

**文件**：[1_scraper/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/1_scraper/run.py)
**功能**：通过 HTTP POST 接口采集药物和医疗器械临床试验机构备案数据，解析字段后批量写入 `cfdi_institution` 主表。

**Config 配置项**：`ScraperConfig`（dataclass），继承 `DatabaseConfig`，含 `[scraper]`+`[cfdi]`+`[api]`+`[drug]`+`[medical_device]` 字段。关键字段：`base_url`（API 地址）、`drug_start_page`/`drug_page_size`（默认 1/4000）、`medical_start_page`/`medical_page_size`（默认 1/4000）、`retry_count`（默认 3）、`timeout`（默认 30s）、`request_delay`（默认 1s）、`json_path`（address.json 路径）。

**执行步骤**：

| 步骤 | 名称                       | 详细操作                                                                                                                                                                                                                                 |
| ---- | -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | 加载配置和初始化           | 调用 `load_config_safe()` 读取 `[scraper]`+`[cfdi]`+`[api]`+`[drug]`+`[medical_device]`+`[database]` 各节；校验 `database_path` 和 `base_url` 非空；调用 `init_db(cfg)` 初始化数据库连接。                                               |
| 2    | 加载区域 address.json 数据 | 解析 `json_path`（相对路径以 `apps/cfdi` 为基准）；调用 `load_region_json(json_path)` 加载省市区地址映射 JSON，用于插入时自动推算 province/city/district。                                                                               |
| 3    | 执行药物数据抓取           | 调用 `_fetch_and_insert(cfg, method="handle06", ...)` 分页采集药物机构：POST 请求 base_url（参数 method=handle06、pageSize、curPage），每页返回 JSON 列表；每页通过 `CFDIInstitutionRepository.batch_insert_from_api()` 批量写入数据库。 |
| 4    | 执行医疗器械数据抓取       | 同步骤 3，但 method=`handle05`，采集医疗器械机构数据。                                                                                                                                                                                   |
| 5    | 汇总结果                   | 汇总药物+医疗器械的 inserted/updated/skipped/errors 四项指标，输出日志。                                                                                                                                                                 |

**分页采集逻辑**（`_fetch_and_insert`）：

- 从 `start_page` 开始，`curPage` 逐页递增；每页独立数据库会话（缩短事务持有时间）。
- 响应 `success=false` 或 `data` 为空时停止分页。
- 响应数据条数 < `page_size` 时视为末页，停止。
- 新记录插入时 `is_download=0`、`is_parsed=0`；已存在记录仅更新列表字段。
- 插入时利用 `region_data`（address.json）从 address 字段推算 province/city/district。
- API 请求头包含 `X-Requested-With`、`Content-Type`、`User-Agent`、`Referer`。

---

### 2.2 Worker 2：unregister — 注销记录检测

**文件**：[2_unregister/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/2_unregister/run.py)
**功能**：请求药物和医疗器械两个 API 接口，收集当前所有备案号，与数据库比对，将不在 API 返回集合中的备案号标记为删除。

**Config 配置项**：`UnregisterConfig`（dataclass），继承 `DatabaseConfig`，含 `[unregister]`+`[cfdi]`+`[api]` 字段。关键字段：`page_size`（默认 5000）、`retry_count`（默认 3）、`timeout`（默认 30s）、`request_delay`（默认 1s）。

**执行步骤**：

| 步骤 | 名称                 | 详细操作                                                                                                                                                                                                                                        |
| ---- | -------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | 加载配置和初始化     | 调用 `load_config_safe()` 读取 `[unregister]`+`[cfdi]`+`[api]`+`[database]` 各节。                                                                                                                                                              |
| 2    | 请求 API 汇总备案号  | 分别请求药物接口（handle06）和医疗器械接口（handle05），分页遍历所有页，从每条记录提取 `recordNo` 字段，合并为 `api_registration_numbers` 集合。                                                                                                |
| 3    | 对比数据库并标记删除 | 调用 `init_db(cfg)` 初始化数据库；通过 `CFDIInstitutionRepository.get_all_registration_numbers()` 读取库内全部备案号；计算差集 `to_mark = db_list - api_set`；调用 `repo.mark_deleted_by_registration_numbers(to_mark)` 批量标记 is_deleted=1。 |
| 4    | 汇总结果             | 输出标记删除数和失败数。                                                                                                                                                                                                                        |

**API 分页逻辑**：与 Worker 1 类似，`curPage` 从 1 开始递增，`data` 为空或长度 < `page_size` 时停止；每条记录的 `recordNo` 字段去空格后加入集合。

---

### 2.3 Worker 3：specialty — 备案专业目录同步

**文件**：[3_specialty/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/3_specialty/run.py)
**功能**：优先从 CFDI 接口获取备案专业目录 `profInfos`，接口失败时回退本地 JSON 文件，解析后分批 upsert 到 `cfdi_specialty` 表。

**Config 配置项**：`SpecialtyConfig`（dataclass），继承 `DatabaseConfig`，含 `[specialty]`+`[api]` 字段。关键字段：`api_url`（默认 CFDI 专业接口地址）、`json_path`（回退 JSON 文件路径）、`retry_count`（默认 3）、`timeout`（默认 30s）。

**执行步骤**：

| 步骤 | 名称                     | 详细操作                                                                                                                                                                                |
| ---- | ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | 加载配置和初始化         | 调用 `load_config_safe()` 读取 `[specialty]`+`[api]`+`[database]` 各节。                                                                                                                |
| 2    | 从接口获取备案专业       | 通过 GET 请求 `api_url` 获取 JSON 响应，调用 `parse_specialty_rows_from_text()` 提取 `profInfos` 数组；成功则调用 `build_specialty_records()` 转换为入库记录，跳过步骤 3。              |
| 3    | 从 JSON 文件获取备案专业 | 接口未获取到数据时执行：解析 `json_path`（相对路径以 `apps/cfdi` 为基准），调用 `load_specialty_rows()` 读取文件并提取 `profInfos`，再调用 `build_specialty_records()` 转换为入库记录。 |
| 4    | 写入 cfdi_specialty 表   | 调用 `init_db(cfg)` 初始化数据库；通过 `CFDISpecialtyRepository.upsert_many(records)` 分批 upsert 写入专业目录（保留统计字段，不覆盖已有统计值）。                                      |
| 5    | 汇总结果                 | 输出解析总数、新增、更新、失败数。                                                                                                                                                      |

**双源回退逻辑**：接口优先 → 接口失败或无数据时回退 JSON 文件 → 文件也不存在时抛 `ValidationError`。

---

### 2.4 Worker 4：investigator — 研究者数据同步

**文件**：[4_investigator/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/4_investigator/run.py)
**功能**：读取 `cfdi_institution` 主表中含研究者 JSON 的记录，多线程解析 JSON 并同步到 `cfdi_investigator` 子表，同时更新主表的 `specialty_count` 和 `investigator_count` 字段。

**Config 配置项**：`InvestigatorConfig`（dataclass），继承 `DatabaseConfig`，含 `[investigator]` 字段。关键字段：`thread_count`（默认 3）。

**执行步骤**：

| 步骤 | 名称                 | 详细操作                                                                                                                                                                                                                                                             |
| ---- | -------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | 加载配置和初始化     | 调用 `load_config_safe()` 读取 `[investigator]`+`[database]` 各节；`thread_count` 最小为 1。                                                                                                                                                                         |
| 2    | 读取待解析记录       | 调用 `_load_pending_rows(cfg)`，通过 `CFDIInvestigatorRepository.list_institutions_with_investigators()` 查询含研究者 JSON 的机构记录，返回 `(registration_number, institution_name, json_data)` 元组列表。                                                          |
| 3    | 划分任务范围         | 调用 `self.split_task_ranges(total_count, cfg.thread_count, start_index=0)` 将记录按线程数切分为索引闭区间。                                                                                                                                                         |
| 4    | 多线程同步研究者数据 | 通过 `self.run_thread_pool()` 提交每个区间的 `_process_range` 任务；每个线程独立 `session_scope`，遍历分配到的记录，调用 `investigator_repo.sync_from_json()` 同步到子表，再调用 `count_investigator_json_stats(json_data)` 统计专业数和研究者数，更新主表统计字段。 |
| 5    | 汇总结果             | 聚合各线程结果，输出同步成功/失败数。                                                                                                                                                                                                                                |

**线程处理逻辑**（`_process_range`）：

- 线程内创建独立的 `session_scope(cfg)` 会话。
- 每条记录 try/except 包裹，单条失败不影响其余记录。
- 使用 `create_tqdm` 显示线程进度条（`position=thread_id-1` 避免多线程进度条重叠）。
- `sync_from_json` 负责解析 JSON 中的专业和研究者列表，upsert 到 `cfdi_investigator`。

---

### 2.5 Worker 5：inspection — 监督检查数据同步

**文件**：[5_inspection/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/5_inspection/run.py)
**功能**：读取 `cfdi_institution` 主表中含监督检查 JSON 的记录，多线程解析 JSON 并同步到 `cfdi_inspection` 子表。

**Config 配置项**：`InspectionConfig`（dataclass），继承 `DatabaseConfig`，含 `[inspection]` 字段。关键字段：`thread_count`（默认 3）。

**执行步骤**：

| 步骤 | 名称                   | 详细操作                                                                                                                                                                                                  |
| ---- | ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | 加载配置和初始化       | 调用 `load_config_safe()` 读取 `[inspection]`+`[database]` 各节。                                                                                                                                         |
| 2    | 读取待解析记录         | 调用 `_load_pending_rows(cfg)`，通过 `CFDIInspectionRepository.list_institutions_with_inspections()` 查询含监督检查 JSON 的机构记录，返回 `(registration_number, institution_name, json_data)` 元组列表。 |
| 3    | 划分任务范围           | 按 `thread_count` 切分索引区间。                                                                                                                                                                          |
| 4    | 多线程同步监督检查数据 | 多线程执行 `_process_range`，每条记录调用 `repo.sync_from_json(reg_num, inst_name, json_data)` 将监督检查条目 upsert 到 `cfdi_inspection`。                                                               |
| 5    | 汇总结果               | 输出同步成功/失败数。                                                                                                                                                                                     |

**线程处理逻辑**：与 Worker 4 结构一致，独立 `session_scope`、逐条 try/except、tqdm 进度条；区别在于不更新主表统计字段，仅写入子表。

---

### 2.6 Worker 6：institution_statistics — 机构统计

**文件**：[6_institution_statistics/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/6_institution_statistics/run.py)
**功能**：根据 `cfdi_investigator` 子表数据，重算 `cfdi_institution` 主表中所有机构的 `specialty_count`（专业总数）和 `investigator_count`（研究者总数）字段。

**Config 配置项**：`InstitutionStatisticsConfig`（dataclass），继承 `DatabaseConfig`，含 `[institution_statistics]` 字段。关键字段：`enabled`（默认 true），无线程数（单线程）。

**执行步骤**：

| 步骤 | 名称                     | 详细操作                                                                                                                                                                                                       |
| ---- | ------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | 加载配置和初始化         | 调用 `load_config_safe()` 读取 `[institution_statistics]`+`[database]` 各节。                                                                                                                                  |
| 2    | 统计机构数量             | 调用 `_count_institutions(cfg)` → `CFDIInstitutionRepository.count_institutions_for_statistics()` 统计待刷新的机构总数；为 0 时直接返回。                                                                      |
| 3    | 重算机构专业与研究者数量 | 调用 `_refresh_institution_counts(cfg)` → `CFDIInstitutionRepository.refresh_all_institution_extract_counts()`，基于 `cfdi_investigator` 子表按 `registration_number` 分组统计专业数和研究者数，批量更新主表。 |
| 4    | 汇总结果                 | 输出总机构数和更新机构数。                                                                                                                                                                                     |

**关键点**：此 Worker 为单线程操作，通过 SQL 聚合直接批量更新，不逐条遍历。应在 Worker 4（研究者同步）完成后执行，确保统计基于最新子表数据。

---

### 2.7 Worker 7：specialty_statistics — 专业统计

**文件**：[7_specialty_statistics/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/7_specialty_statistics/run.py)
**功能**：基于 `cfdi_specialty` 专业目录和 `cfdi_investigator` 子表，重算 `cfdi_specialty` 表中每个专业节点的六个统计字段：机构总数、药物机构数、器械机构数、研究者总数、药物研究者数、器械研究者数。

**Config 配置项**：`SpecialtyStatisticsConfig`（dataclass），继承 `DatabaseConfig`，含 `[specialty_statistics]` 字段。关键字段：`enabled`（默认 true），单线程执行。

**执行步骤**：

| 步骤 | 名称                     | 详细操作                                                                                                                                                                                                                                               |
| ---- | ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1    | 加载配置和初始化         | 调用 `load_config_safe()` 读取 `[specialty_statistics]`+`[database]` 各节。                                                                                                                                                                            |
| 2    | 读取专业目录             | 调用 `_load_specialties(cfg)` → `CFDISpecialtyRepository.list_all_specialties()` 读取全量专业目录；为空时警告并返回。                                                                                                                                  |
| 3    | 重算专业机构与研究者数量 | 遍历每个专业节点，使用自身的 `full_name` 调用 `repo.calculate_counts_by_full_names([full_name])` 通过 `cfdi_investigator.specialty_name` 前缀匹配统计，再调用 `repo.update_specialty_counts()` 更新六个统计字段；全部更新后一次性 `session.commit()`。 |
| 4    | 汇总结果                 | 输出专业总数和更新专业数。                                                                                                                                                                                                                             |

**统计逻辑**：

- 每个专业节点按自身 `full_name` 前缀匹配统计，父节点不做子级累加。
- 区分药物/器械机构：通过机构登记号前缀或主表类型字段区分（具体逻辑在 Repository 层）。
- 全部更新后一次性 commit，保证事务一致性。

**前置依赖**：必须在 Worker 1（scraper 写入主表）、Worker 3（specialty 写入专业目录）和 Worker 4（investigator 同步到子表）之后执行。

---

## 三、总结

### 3.1 流水线依赖关系

```
scraper (1) ──→ unregister (2) ──→ investigator (4) ──→ institution_statistics (6)
     │                                       │
     │                                       └──→ specialty_statistics (7)
     │
     ├──→ inspection (5)
     │
     └──→ specialty (3) ────────────────────→ specialty_statistics (7)
```

- Worker 1（scraper）是数据入口，必须最先执行。
- Worker 2（unregister）依赖 Worker 1 已写入主表记录，通过 API 对比标记删除。
- Worker 3（specialty）独立于主表数据，优先从接口获取专业目录，失败回退本地 JSON 文件。
- Worker 4（investigator）和 Worker 5（inspection）均依赖 Worker 1 写入的 JSON 字段，两者独立并行（但当前 main.py 顺序执行）。
- Worker 6（institution_statistics）依赖 Worker 4 已写入研究者子表，重算主表统计字段。
- Worker 7（specialty_statistics）依赖 Worker 3 已写入专业目录和 Worker 4 已写入研究者子表，重算专业统计字段。

### 3.2 技术特征

| 特征         | 说明                                                                                                                                            |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| 网络请求方式 | 同步 HTTP POST（`common.http.post_request`），无浏览器渲染；Worker 3 使用 GET 请求                                                              |
| 数据库       | SQLite（WAL 模式），所有 Worker 共享同一个 `spider-cfdi.db`                                                                                     |
| 并发模型     | Worker 4/5 使用 `ThreadPoolExecutor` 多线程；其余 Worker 单线程                                                                                 |
| 地址解析     | Worker 1 写入时利用 `address.json` 从 address 字段推算省市区                                                                                    |
| 专业目录双源 | Worker 3 优先从 CFDI 接口获取 `profInfos`，失败回退本地 JSON 文件                                                                               |
| 批量写入     | Worker 1 每页独立会话批量 upsert；Worker 3 分批 upsert 保留统计字段；Worker 4/5 线程内逐条写入（各线程独立 session）；Worker 6/7 单事务批量更新 |
| 错误处理     | 单条记录失败不中断线程；整页/整批数据库错误通过 `DatabaseError` 向上抛出，由 BaseWorker 统一捕获                                                |
| 进度显示     | 多线程 Worker 使用 tqdm 进度条（position 按 thread_id 错开）                                                                                    |

### 3.3 关键业务规则

1. **API 接口区分**：药物机构用 `method=handle06`，医疗器械机构用 `method=handle05`，两者数据合并写入同一张 `cfdi_institution` 表。
2. **备案号唯一**：`registration_number`（recordNo）是主表唯一键，新旧数据通过它 upsert。
3. **注销检测逻辑**：数据库中存在但 API 已不返回的备案号标记为 `is_deleted=1`（非物理删除）。
4. **专业目录双源回退**：优先接口获取 → 失败回退 JSON 文件 → 文件也不存在则抛异常，保证专业目录一定可初始化。
5. **专业统计前缀匹配**：每个专业节点按自身 `full_name` 前缀匹配 `cfdi_investigator.specialty_name` 统计，父节点不做子级累加。
6. **统计重算幂等**：Worker 6 和 Worker 7 均为全量重算，可重复执行，每次结果一致。
7. **专业 upsert 保留统计字段**：Worker 3 写入时使用 `upsert_many`，已存在记录的统计字段不被覆盖，仅更新目录字段。

### 3.4 实现注意事项（跨语言重写/回归参考）

| 模块         | 要点                                                                                                                                                              |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| HTTP 请求    | POST `application/x-www-form-urlencoded`；必带 `X-Requested-With: XMLHttpRequest` 和 `Referer`；支持重试（retry_count=3）和请求间隔（request_delay=1s）；超时 30s |
| 分页         | `curPage` 从 1 开始，`pageSize` 默认 4000；`data` 为空或返回条数 < `pageSize` 时结束                                                                              |
| JSON 解析    | 主表 `registered_specialty_and_principal_investigator` 和 `supervision_inspection_info` 字段存储 JSON 文本，需解析为结构化数据再写入子表                          |
| 省市区推算   | address.json 是一个地址映射表，key 为地址片段，value 为省市区；用于从机构地址字符串中自动补全 province/city/district                                              |
| 专业目录双源 | 接口 GET 请求 → 解析 `profInfos` → 失败回退 JSON 文件 → 解析 `profInfos` → `build_specialty_records()` 生成记录 → upsert 入 `cfdi_specialty`                      |
| 多线程写入   | 每个线程独立 SQLite session（`session_scope`），避免线程间共享 session；批量写入时控制事务大小                                                                    |
| 专业统计     | 按每个专业节点的 `full_name` 前缀匹配 `cfdi_investigator.specialty_name`，一次性 commit                                                                           |
