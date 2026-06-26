# Region 项目 — 优化方案

> 分析日期：2026-06-25
> 分析范围：`trials-spider/apps/region` 全部代码文件

---

## 一、优化项总览

| 编号 | 优先级 | 类别 | 问题/优化项 | 影响范围 | 状态 |
|------|--------|------|------------|---------|------|
| 1 | 🟡 | 规范合规 | 缺少独立运行入口 main.py | 所有 Worker 目录 | ✅ 已标准化 |
| 2 | 🟡 | 规范合规 | thread_count 配置未使用 | 4_classification/run.py | ✅ 已解决 |
| 3 | 🔴 | 规范合规 | 批量写入缺少分批提交 | 多处 | ✅ 已完成 |
| 4 | 🟡 | 规范合规 | if/for 缺少单行中文注释 | 4_classification/run.py | ✅ 已解决 |
| 5 | 🟡 | 规范合规 | 函数排序不符合自顶向下 | 所有 Worker run.py | ✅ 已解决 |
| 6 | 🟢 | 规范合规 | 浏览器线程隔离（当前单线程无影响） | 1_country_code, 3_xzqh_mca | ✅ 已完成 |
| 7 | 🔴 | 代码缺陷 | config.ini 注释错误（areas→region） | config.ini | ✅ 已修复 |
| 8 | 🔴 | 代码缺陷 | import 路径不一致 | parser_country_code.py | ✅ 已修复 |
| 9 | 🟡 | 代码缺陷 | _text() 函数重复定义 | parser_country_code.py, parser_xzqh.py | ✅ 已修复 |
| 10 | 🟡 | 代码缺陷 | utils 归类函数内部创建 Repository | dmfw_mca.py, xzqh_mca.py | ✅ 已修复 |
| 11 | 🟡 | 代码缺陷 | 未使用的函数和导入 | parser_xzqh.py | ✅ 已修复 |
| 12 | 🟡 | 代码缺陷 | 常量重复定义 | region_standard_flat.py | ✅ 已修复 |
| 13 | 🟡 | 代码缺陷 | Repository docstring 为 TBD | 多个 Repository | ✅ 已修复 |
| 14 | 🔴 | 性能优化 | upsert 逐条 commit | region_standard_flat.py | ✅ 已完成 |
| 15 | 🔴 | 性能优化 | update_postal_code 逐条 commit | region_standard_flat.py | ✅ 已完成 |
| 16 | 🟢 | 设计优化 | DmfwMca 步骤 3/4/5 可合并 | 2_dmfw_mca/run.py | ✅ 已完成 |
| 17 | 🟢 | 设计优化 | GBK 编码未文档化 | 3_xzqh_mca/run.py | ✅ 已完成 |
| 18 | 🔴 | 性能优化 | _step_dmfw N+1 查询 | 4_classification/run.py | ✅ 已完成 |
| 19 | 🔴 | 性能优化 | _step_postal N+1 查询 | 4_classification/run.py | ✅ 已完成 |
| 20 | 🟢 | 设计优化 | 浏览器抓取逻辑合并 | 1_country_code, 3_xzqh_mca | ⏸ 不再适用 |
| 21 | 🟢 | 设计优化 | search_keywords 注释完善 | search_keywords.py | ✅ 已完成 |
| 22 | 🟢 | 设计优化 | ClassificationWorker 增量模式 | 4_classification/run.py | ⏸ 暂不实施 |

---

## 二、逐项修改方案

### 2.1 规范合规

#### 编号 1：缺少独立运行入口 main.py（🟡）

**现状**：5 个 Worker 目录均无 `main.py`，仅在 `run.py` 末尾用 `if __name__ == "__main__": XxxWorker.main()` 替代。

**修改方案**：经规范评审，确定 `run.py` 末尾的 `if __name__ == "__main__": XxxWorker.main()` 即为标准入口，**无需单独创建 `main.py`**。规范已同步更新。

**涉及文件**：所有 Worker 目录

**状态**：✅ 已标准化

---

#### 编号 2：thread_count 配置未使用（🟡）

**现状**：`ClassificationConfig` 已移除 `thread_count` 字段，仅保留 `name`、`enabled`、`log_filename` 三个字段。

**修改方案**：不再有未使用的配置项。

**涉及文件**：`4_classification/run.py`

**状态**：✅ 已解决

---

#### 编号 3：批量写入缺少分批提交（🔴）

**现状**：原 `ClassificationWorker` 各步骤中逐条调用 `upsert()` / `update_postal_code()`，每条独立 commit；Repository 的 `upsert_many` 等方法也是逐条 `get_or_none` 后统一 commit。

**修改方案**：

- `ClassificationWorker._step_country_code` / `_step_xzqh`：改用 `flat_repo.upsert_many_skip_existing`（预加载路径键 + 分批提交 + 单批失败逐条回退）
- `ClassificationWorker._step_dmfw`：预加载 `get_target_level_path_id_map` 后批量分流插入/更新
- `ClassificationWorker._step_postal`：改用 `flat_repo.update_postal_code_many` 批量提交
- `RegionXzqhMcaRepository.insert_many`：加入预加载唯一键集合 + 分批提交
- `RegionStandardFlatRepository.upsert_many_skip_existing`：加入 `_load_existing_path_keys` 预加载 + 分批提交

**涉及文件**：`4_classification/run.py`、`region_standard_flat.py`、`region_xzqh_mca.py` 等

**状态**：✅ 已完成

---

#### 编号 4：if/for 缺少单行中文注释（🟡）

**现状**：`ClassificationWorker` 的 `_step_country_code`、`_step_dmfw`、`_step_postal` 中均已使用 `# region` 模式添加中文注释。

**修改方案**：各步骤的 docstring 和 `with self.step(...)` 块也均有中文描述。

**涉及文件**：`4_classification/run.py`

**状态**：✅ 已解决

---

#### 编号 5：函数排序不符合自顶向下（🟡）

**现状**：所有 5 个 Worker 的 `run.py` 均已采用"自顶向下"排列：`load_config` 在前，`_execute_steps` 居中，辅助方法在后。

**修改方案**：已完成排序调整。

**涉及文件**：所有 Worker `run.py`

**状态**：✅ 已解决

---

#### 编号 6：浏览器线程隔离（🟢）

**现状**：`CountryCodeWorker` 实际使用 HTTP 请求而非浏览器，`XzqhMcaWorker` 使用 `BrowserManager` 上下文管理器。两个 Worker 均为单线程运行。

**修改方案**：已在两个 Worker 的类 docstring 中明确说明当前单线程设计及未来多线程化注意事项。

**涉及文件**：`1_country_code/run.py`、`3_xzqh_mca/run.py`

**状态**：✅ 已完成

---

### 2.2 代码缺陷

#### 编号 7：config.ini 注释错误（🔴）

**现状**：`config.ini` 第 6 行注释写的是 `apps/areas`，实际应为 `apps/region`。

**修改方案**：修正为 `; - 本文件仅供 apps/region 使用`。

**涉及文件**：`config.ini`

**状态**：✅ 已修复

---

#### 编号 8：import 路径不一致（🔴）

**现状**：`utils/parser_country_code.py` 使用 `from utils.download import download_image_to_base64`，其他模块使用绝对路径。

**修改方案**：统一为 `from apps.region.utils.download import download_image_to_base64`。

**涉及文件**：`parser_country_code.py`

**状态**：✅ 已修复

---

#### 编号 9：_text() 函数重复定义（🟡）

**现状**：`parser_country_code.py` 和 `parser_xzqh.py` 定义了完全相同的 `_text()` 辅助函数。

**修改方案**：新建 `utils/html_helpers.py`，抽取 `extract_node_text` 公共函数，两个解析器统一导入。

**涉及文件**：`parser_country_code.py`、`parser_xzqh.py`、`html_helpers.py`（新建）

**状态**：✅ 已修复

---

#### 编号 10：utils 归类函数内部创建 Repository（🟡）

**现状**：`build_dmfw_flat_rows()` 和 `build_xzqh_province_city_rows()` 内部创建 Repository 实例并执行数据库查询，违反 utils 模块"不含数据库访问"原则。

**修改方案**：将数据查询移到 Worker 层，utils 函数只接收已查询的数据列表作为参数。

**涉及文件**：`dmfw_mca.py`、`xzqh_mca.py`、`4_classification/run.py`

**状态**：✅ 已修复

---

#### 编号 11：未使用的函数和导入（🟡）

**现状**：`parser_xzqh.py` 中 `parse_page_to_list()` 函数和 `Page` 导入未被任何文件调用。

**修改方案**：移除未使用的函数和导入。

**涉及文件**：`parser_xzqh.py`

**状态**：✅ 已修复

---

#### 编号 12：常量重复定义（🟡）

**现状**：`region_standard_flat.py` 中定义的常量与 `apps/region/constants.py` 完全重复。

**修改方案**：Repository 层从 `apps.region.constants` 导入，`ImportError` 时回退到本地默认值。

**涉及文件**：`region_standard_flat.py`

**状态**：✅ 已修复

---

#### 编号 13：Repository docstring 为 TBD（🟡）

**现状**：多个 Repository 方法的 docstring 仅写 `"""TBD."""`。

**修改方案**：补全为含 Args / Returns 的完整格式。

**涉及文件**：`region_standard_flat.py`、`region_country_code.py`、`region_xzqh_mca.py`

**状态**：✅ 已修复

---

### 2.3 性能优化

#### 编号 14：upsert 逐条 commit（🔴）

**现状**：`RegionStandardFlatRepository.upsert` 每条记录都执行一次 `commit()`，数千条数据意味着数千次磁盘写入。

**修改方案**：新增 `upsert_many_skip_existing`，`ClassificationWorker._step_country_code`、`_step_xzqh`、`_step_dmfw` 改为批量插入不存在路径。

**涉及文件**：`region_standard_flat.py`、`4_classification/run.py`

**状态**：✅ 已完成

---

#### 编号 15：update_postal_code 逐条 commit（🔴）

**现状**：每条邮编更新都独立 commit。

**修改方案**：新增 `update_postal_code_many`，`ClassificationWorker._step_postal` 收集有效邮编后统一批量提交。

**涉及文件**：`region_standard_flat.py`、`4_classification/run.py`

**状态**：✅ 已完成

---

#### 编号 18：_step_dmfw N+1 查询（🔴）

**现状**：对于 dmfw 数千条记录，每条至少执行 2 次数据库操作（1 次查询 + 1 次写入），总计上万次数据库交互。

**修改方案**：通过 `get_target_level_path_id_map` 预加载已有路径到 id 的映射，在内存中判断更新或插入，并分别批量提交。

**涉及文件**：`4_classification/run.py`

**状态**：✅ 已完成

---

#### 编号 19：_step_postal N+1 查询（🔴）

**现状**：每条城市/区县记录都执行一次 `xzqh_repo.get_postal_code_for_city/district` 查询 + 一次 `flat_repo.update_postal_code` 更新。

**修改方案**：
- `flat_repo.update_postal_code` 改为收集后调用 `update_postal_code_many` 批量更新
- `xzqh_repo` 的逐条查询替换为 `build_postal_code_map()` 一次性预加载 city/district 两级邮编映射
- Worker 侧新增模块级 `_lookup_postal_code` 辅助函数，从预加载映射反查邮编

**涉及文件**：`4_classification/run.py`、`region_standard_flat.py`、`region_xzqh_mca.py`

**状态**：✅ 已完成

---

### 2.4 设计优化

#### 编号 16：DmfwMca 步骤 3/4/5 可合并（🟢）

**现状**：三个步骤逻辑完全相同（`_run_level_task` 仅 `level` 参数不同）。

**修改方案**：合并为一个步骤"分级采集二/三/四级数据"，内部 `for level in (1, 2, 3)` 循环调用 `_run_level_task`；步骤编号从 6 个压缩为 4 个。

**涉及文件**：`2_dmfw_mca/run.py`

**状态**：✅ 已完成

---

#### 编号 17：GBK 编码未文档化（🟢）

**现状**：Worker 1 使用 UTF-8，Worker 3 使用 GBK，编码策略不同但未说明。

**修改方案**：在 `_save_html` 的写入行添加单行注释，说明目标站为 GBK 编码。

**涉及文件**：`3_xzqh_mca/run.py`

**状态**：✅ 已完成

---

#### 编号 20：浏览器抓取逻辑合并（🟢）

**现状**：`CountryCodeWorker` 实际使用 HTTP 请求获取 HTML，`XzqhMcaWorker` 使用 Playwright 浏览器，两者 HTML 获取方式根本不同，不适合合并。

**涉及文件**：`1_country_code/run.py`、`3_xzqh_mca/run.py`

**状态**：⏸ 不再适用

---

#### 编号 21：search_keywords 注释完善（🟢）

**现状**：`search_keywords.py` 第 42 行有"步骤 2"注释但无"步骤 1"，编号不连贯。

**修改方案**：将 `步骤 2` 改为 `步骤 1`。

**涉及文件**：`search_keywords.py`

**状态**：✅ 已完成

---

#### 编号 22：ClassificationWorker 增量模式（🟢）

**现状**：每次运行都全量重新归类，即使源数据未变化。

**修改方案**：增加增量判断逻辑，基于 `updated_at` 时间戳检查源表是否有新数据，无变化则跳过归类。

**涉及文件**：`4_classification/run.py`

**状态**：⏸ 暂不实施（属新功能，规范禁止主动加功能）

---

## 三、执行状态总结

### 3.1 已修复 ✅

| 编号 | 问题 | 修复内容摘要 |
|------|------|-------------|
| 1 | 缺少独立运行入口 main.py | 确认 `run.py` 末尾 `if __name__ == "__main__"` 即为标准入口 |
| 2 | thread_count 配置未使用 | 移除 `ClassificationConfig` 中未使用的 `thread_count` 字段 |
| 3 | 批量写入缺少分批提交 | 所有逐条 commit 改为批量提交 + 预加载 + 分批回退 |
| 4 | if/for 缺少单行中文注释 | 关键步骤已添加中文注释 |
| 5 | 函数排序不符合自顶向下 | 所有 Worker 调整为自顶向下排列 |
| 6 | 浏览器线程隔离 | 类 docstring 中说明单线程设计及未来注意事项 |
| 7 | config.ini 注释错误 | `apps/areas` → `apps/region` |
| 8 | import 路径不一致 | 统一为 `apps.region.utils.download` 绝对导入 |
| 9 | _text() 函数重复定义 | 抽取到 `utils/html_helpers.py` 公共模块 |
| 10 | utils 归类函数内部创建 Repository | 数据库查询移到 Worker 层，utils 变为纯转换函数 |
| 11 | 未使用的函数和导入 | 移除 `parse_page_to_list()` 和 `Page` 导入 |
| 12 | 常量重复定义 | Repository 从 `apps.region.constants` 导入 |
| 13 | Repository docstring 为 TBD | 所有方法补全为含 Args/Returns 的完整 docstring |
| 14 | upsert 逐条 commit | 新增 `upsert_many_skip_existing` 批量方法 |
| 15 | update_postal_code 逐条 commit | 新增 `update_postal_code_many` 批量方法 |
| 16 | DmfwMca 步骤合并 | 三个分级采集步骤合并为一个 |
| 17 | GBK 编码未文档化 | 添加注释说明目标站为 GBK 编码 |
| 18 | _step_dmfw N+1 查询 | 预加载路径映射 + 内存分流 + 批量提交 |
| 19 | _step_postal N+1 查询 | 预加载邮编映射 + `update_postal_code_many` 批量更新 |
| 21 | search_keywords 注释完善 | `步骤 2` → `步骤 1` |

### 3.2 部分完成 🟡

（无）

### 3.3 未修复 ❌

（无）

### 3.4 暂不实施 ⏸

| 编号 | 问题 | 暂缓原因 |
|------|------|----------|
| 20 | 浏览器抓取逻辑合并 | 两个 Worker 获取 HTML 方式根本不同（HTTP vs Playwright），不适合合并 |
| 22 | ClassificationWorker 增量模式 | 属新功能开发，规范禁止主动添加功能 |

---

## 附录

### A.1 项目概述

`apps/region` 是地区数据采集与标准化应用，负责从多个权威数据源采集行政区划数据，经过归类合并后生成标准化的 `address.json` 文件。整体流程为：**采集 → 解析 → 入库 → 归类 → 导出**。

### A.2 架构设计

```
apps/region/
├── main.py              # 应用入口，编排 5 个 Worker 顺序执行
├── config.ini           # 统一配置文件
├── constants.py         # 通用常量（target_level 枚举、国家名称）
├── utils/               # 纯业务工具函数（解析、归类、关键词构建）
└── workers/
    ├── 1_country_code/   # Worker 1：国家/区划代码采集
    ├── 2_dmfw_mca/       # Worker 2：地名服务 API 采集
    ├── 3_xzqh_mca/       # Worker 3：行政区划页面采集
    ├── 4_classification/  # Worker 4：多源数据归类合并
    └── 5_generate/       # Worker 5：生成 address.json
```

### A.3 Worker 职责

| Worker | 职责 | 数据流向 |
|--------|------|----------|
| CountryCodeWorker | 抓取 guojiadaima.com 国家代码页面 | `web_url` → HTML → `region_country_code` 表 |
| DmfwMcaWorker | 分级请求 dmfw.mca.gov.cn API | `getList API` → JSON → `region_dmfw_mca` 表 |
| XzqhMcaWorker | 抓取民政部行政区划查询页面 | `web_url` → HTML (GBK) → `region_xzqh_mca` 表 |
| ClassificationWorker | 三源数据归类合并 | 三张源表 → `region_standard_flat` 表 |
| GenerateWorker | 构建层级结构导出 JSON | `region_standard_flat` → `address.json` |

### A.4 实施建议

所有优化项均已完成。分类优先级：

1. **第一阶段（紧急修复）**：config.ini 注释、import 路径统一 ✅
2. **第二阶段（性能优化）**：Repository 批量方法 + N+1 查询优化 ✅
3. **第三阶段（规范合规）**：main.py 标准化、函数排序、注释补全 ✅
4. **第四阶段（代码质量）**：消除重复、去除 utils 数据库依赖、补全 docstring ✅
5. **第五阶段（设计优化）**：DmfwMca 步骤合并 ✅；增量模式 ⏸ 暂不实施