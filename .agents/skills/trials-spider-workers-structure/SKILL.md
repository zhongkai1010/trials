---
name: trials-spider-workers-structure
description: trials-spider Worker 开发规范。创建或修改 apps/*/workers/* 时必须遵循。涵盖目录结构、BaseWorker 继承、Config、步骤编排、多线程、浏览器隔离、抽象边界、数据库写入安全（Repository 抛异常、Worker 记日志）、workers 注册与应用 main 编排。
---

# trials-spider Worker 开发规范

本 Skill 定义 `trials-spider/apps/*/workers/*` 的统一结构。数据库读写同时读取 [trials-spider-sqlite](../trials-spider-sqlite/SKILL.md)；Python 注释与类型要求同时遵循 `.agents/rules/trials-python-style.md`。

## Quick Start

| 项 | 规范 |
| --- | --- |
| 目录 | `1_scraper`、`2_download` 等数字前缀表示执行顺序 |
| 核心文件 | `run.py` 包含 Config dataclass、Worker 类和 `if __name__ == "__main__"` 入口 |
| 禁止 | `task.py`、`def run()` 兼容函数、`apps/*/database/`、独立 `_XxxPageTask` 类 |
| 步骤 | `with self.step(n, desc)` 记录步骤与分隔线 |
| 并发 | `split_task_ranges` + `run_thread_pool` + Worker `@staticmethod` |
| 抽象 | 不新增 Worker 中间基类；公共能力复用 `BaseWorker`、`utils/` 纯函数、`Repository` |
| 浏览器 | 每线程独立 browser；`try/finally` 释放；线程内可复用 context/page |
| 写入 | 分批提交 + 逐条回退；Repository 抛异常不写日志，Worker 捕获并记录 |
| 方法顺序 | `SECTION` → `load_config()` → `_execute_steps()` → 静态/实例辅助方法（**禁止**辅助方法写在 `_execute_steps` 之前） |

## Agent 执行顺序（强制）

创建或修改 Worker 时，**必须先读 skill 再写代码**，禁止「先实现功能、后补规范」：

1. 读取本 Skill 与 [worker-structure.md](references/worker-structure.md)。
2. 打开同 app 内一个结构相近的 reference worker（如 `apps/cfdi/workers/2_unregister/run.py`），对照方法顺序与行密度。
3. 按规范搭 `run.py` 骨架（Config → `_execute_steps` → 辅助方法），再填业务逻辑。
4. 改完后**逐项过下方「自检清单」**，并执行「改完验收」命令，全部通过再交付。

## 按任务读取 Reference

- 新建或重排 Worker 文件：读取 [worker-structure.md](references/worker-structure.md)。
- 修改多线程、分页抓取、Playwright/Selenium：读取 [concurrency-browser.md](references/concurrency-browser.md)。
- 判断是否抽基类、抽工具函数、移动 utils：读取 [abstraction-boundary.md](references/abstraction-boundary.md)。
- 修改批量写库、upsert、异常回退、Repository 与 Worker 日志边界：读取 [write-safety.md](references/write-safety.md)。

## 必须遵守

1. `run.py` 中仅保留一个 Worker 类和一个 Config dataclass；无特殊场景不创建 Worker 级 `main.py`。
2. Config 直接继承 `DatabaseConfig`、`BrowserConfig` 等公共配置基类，不新增应用级共享 Config 包装。
3. `load_config()` 在 Worker 内读取本 Worker 的 `config.ini` 节点；不要恢复 `_load_xxx_config()` 或 `apps/<app>/utils/config.py` 按 worker 拆加载函数。
4. `_execute_steps()` 使用 `with self.step(n, "描述")` 编排，最后一步通常 `end_division=False`；**必须写在所有静态/实例辅助方法之前**（见 [worker-structure.md § run.py 顺序](references/worker-structure.md#runpy-顺序)）。
5. 写库步骤捕获 `DatabaseError` 时调用 `self.on_step_error(exc)`，与同 app reference worker 保持一致。
6. 多线程任务提交 `XxxWorker._process_xxx` 静态方法，不通过 `_Holder` 间接提交。
7. 纯解析、清洗、文件处理逻辑放 `apps/<app>/utils/`；数据库访问走 `database.repositories`。
8. 新增 Worker 后同步更新 `workers/__init__.py` 映射与应用 `main.py` 的 `_WORKER_CLASSES`。
9. `run.py` 的 docstring、步骤、日志、`# region` 标题和普通注释默认使用简体中文。
10. **`_execute_steps()` 及 Worker 静态方法内**：`if`、`for`、**关键函数/方法调用**（含 `utils`、Repository、本类 `@staticmethod`）须加单行中文注释，说明业务意图；细则见 `.agents/rules/trials-python-style.md`「单行注释要求」。
11. **Repository 不写日志、不吞异常**：批量写入失败由 Repository 抛出结构化异常（如 `StatisticInsertError`）；失败条数、原因、修复提示由 Worker 或 `apps/<app>/utils/` 辅助函数捕获后记录。

## 禁止模式

- 新增或恢复 `def run(section, config, logger)` 兼容入口。
- 新增 `task.py` 或 `_XxxPageTask` 独立任务类。
- 在 Worker 中裸写 SQL 或引用 `apps/*/database/*`。
- 跨线程共享 browser/context/page。
- 在 Repository 内使用 `logger` / `loguru` 记录业务失败日志。
- 为相似 Worker 抽取 `CategoryCleansingWorker`、`SourceExtractWorker` 等中间基类。

## 自检清单

**结构**

- [ ] 文件仅有 `run.py` + `__init__.py`（可选 `__main__.py`），无 `task.py`。
- [ ] `run.py` 仅一个 Worker 类 + Config dataclass。
- [ ] `run.py` 末尾存在 `if __name__ == "__main__": XxxWorker.main()`。
- [ ] **`load_config()` 在 `_execute_steps()` 之前；所有 `_xxx` 辅助方法在 `_execute_steps()` 之后**（禁止辅助方法插在两者之间或写在 `_execute_steps` 前）。
- [ ] `load_config()` 内联读取配置，无 `_load_xxx_config`。
- [ ] 步骤使用 `with self.step(n, desc)`；写库步骤对 `DatabaseError` 使用 `on_step_error`。

**并发 / 浏览器 / 写库**

- [ ] 并发使用 `XxxWorker._process_xxx` 静态方法 + `run_thread_pool`。
- [ ] 数据库使用 `database.repositories`，无 `apps/*/database`。
- [ ] 涉及浏览器时，每线程独立创建/销毁 browser。
- [ ] 批量写入使用分批提交 + 逐条回退。
- [ ] Repository 批量写入失败抛结构化异常，不在 Repository 内打日志。
- [ ] Worker（或 `utils` 辅助函数）捕获写库异常并记录失败条数、原因与修复提示。

**注释与注册**

- [ ] `_execute_steps()` / 静态方法内：`if`、`for`、关键函数调用均有单行中文注释（业务意图）。
- [ ] `workers/__init__.py` 与应用 `main.py` 已注册新 Worker。

## 改完验收（交付前必做）

对照同 app 内 reference worker（结构相近者优先，如单表 sync 对 `2_unregister`）：

1. **行密度**：普通 Worker 的 `run.py` 通常 150～350 行；若 **>400 行** 或 **约为 reference 的 2 倍以上**，检查是否出现「每行之间多空一行」等格式污染。
2. **方法顺序**：在编辑器中折叠类体，确认 `_execute_steps` 位于第一个业务方法块，辅助方法在其后。
3. **命令**（在 `trials-spider` 目录）：

```bash
python -m py_compile apps/<app>/workers/<N>_<name>/run.py
python ../scripts/utils/pyrefly_check.py --module trials-spider
```

4. 若改动涉及解析/写库逻辑，用最小样本跑通一次 worker 或相关单测。

## 适用范围

在 `trials-spider` 中新增或修改 `apps/*/workers/*`、调整执行顺序、拆分并发逻辑或抽取 `utils` 辅助模块时，必须使用本 Skill。
