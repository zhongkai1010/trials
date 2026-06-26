# CFDI 项目 — 优化方案

> 分析范围：`trials-spider/apps/cfdi` 全部代码文件
> 分析日期：2026-06-12

---

## 一、优化项总览

| 编号 | 优先级 | 类别 | 问题/优化项 | 影响范围 | 状态 |
|------|--------|------|------------|---------|------|
| 1 | 🔴 高 | 数据安全 | 批量写入无异常保护，整批失败时记录全部丢失 | 3_parse, 5_load, 6_merge | ❌ 未修复 |
| 2 | 🟡 中 | 资源管理 | 下载 Worker 多线程异常时浏览器未充分释放 | 2_download | ❌ 未修复 |
| 3 | 🟡 中 | 代码规范 | 关键循环和判断缺少业务意图中文注释 | 2_download, 3_parse | ❌ 未修复 |
| 4 | ⬜ 低 | 代码规范 | 函数排序不符合自顶向下规范 | 1_fetch, 2_download | ❌ 未修复 |
| 5 | 🟡 中 | 性能优化 | 下载 Worker 浏览器连接可复用，减少启动开销 | 2_download | ❌ 未修复 |
| 6 | 🟡 中 | 性能优化 | 合并 Worker 去重逻辑可改为流式处理降低内存 | 6_merge | ❌ 未修复 |

---

## 二、逐项修改方案

### 2.1 数据安全

#### 编号 1：批量写入无异常保护（🔴 高优先级）

**现状**：`3_parse`、`5_load`、`6_merge` 三个 Worker 在批量写入时未分批提交，整批失败时所有记录丢失，无法追溯哪些记录失败。

**修改方案**：

```python
@staticmethod
def _safe_batch_upsert(repo, records, logger, batch_size=500):
    """分批 upsert，单批失败记录日志并跳过该批。"""
    total_written = 0
    for i in range(0, len(records), batch_size):
        batch = records[i : i + batch_size]
        try:
            total_written += repo.batch_upsert(batch)
        except Exception:
            logger.warning("  批次 [%d:%d] 写入失败，跳过该批", i, i + len(batch))
    return total_written
```

**涉及文件**：[3_parse/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/3_parse/run.py)、[5_load/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/5_load/run.py)、[6_merge/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/6_merge/run.py)

**状态**：❌ 未修复

---

### 2.2 资源管理

#### 编号 2：下载 Worker 浏览器资源未充分释放（🟡 中优先级）

**现状**：多线程下载时，每线程独立 Playwright 实例，异常时可能存在浏览器未释放的情况。

**修改方案**：确保 `try/finally` 中正确调用 `browser.close()`。

**涉及文件**：[2_download/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/2_download/run.py)

**状态**：❌ 未修复

---

### 2.3 代码规范

#### 编号 3：缺少单行中文注释（🟡 中优先级）

**现状**：`2_download`、`3_parse` 中关键循环和判断缺少业务意图注释；`3_parse` 的 `_process_range` 中关键解析步骤也缺少注释。

**修改方案**：补充 `if`/`for`/函数调用单行中文注释。

**涉及文件**：[2_download/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/2_download/run.py)、[3_parse/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/3_parse/run.py)

**状态**：❌ 未修复

#### 编号 4：函数排序不规范（⬜ 低优先级）

**现状**：`1_fetch`、`2_download` 中函数排序不符合自顶向下规范。

**修改方案**：调整为自顶向下排序。

**涉及文件**：[1_fetch/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/1_fetch/run.py)、[2_download/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/2_download/run.py)

**状态**：❌ 未修复

---

### 2.4 性能优化

#### 编号 5：下载 Worker 浏览器连接复用（🟡 中优先级）

**现状**：每线程独立 Playwright 实例，频繁创建和销毁浏览器。

**修改方案**：考虑线程池内复用浏览器上下文，减少启动开销。

**涉及文件**：[2_download/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/2_download/run.py)

**状态**：❌ 未修复

#### 编号 6：合并 Worker 去重逻辑流式处理（🟡 中优先级）

**现状**：`MergeWorker` 全量加载后分组去重，内存占用较高。

**修改方案**：改为流式处理，分批读取、分批合并。

**涉及文件**：[6_merge/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/6_merge/run.py)

**状态**：❌ 未修复

---

## 三、执行状态总结

### 3.1 已修复 ✅

| 编号 | 问题 | 修复内容摘要 |
|------|------|-------------|
| — | — | 暂无已修复项 |

### 3.2 部分完成 🟡

| 编号 | 问题 | 剩余工作 |
|------|------|---------|
| — | — | 暂无部分完成项 |

### 3.3 未修复 ❌

| 编号 | 问题 | 原因/备注 |
|------|------|----------|
| 1 | 批量写入无异常保护 | 待实施 |
| 2 | 浏览器资源未充分释放 | 待实施 |
| 3 | 缺少单行中文注释 | 待实施 |
| 4 | 函数排序不规范 | 低优先级，待排期 |
| 5 | 浏览器连接复用 | 需测试稳定性 |
| 6 | 合并去重流式处理 | 需调整去重逻辑 |

### 3.4 暂不实施 ⏸

| 编号 | 问题 | 暂缓原因 |
|------|------|---------|
| — | — | 暂无暂缓项 |

---

## 附录

### A. 项目概述

`apps/cfdi` 是 trials-spider 中的 CFDI（国家药品监督管理局食品药品审核查验中心）药品注册核查数据采集应用。通过下载、解析、验证码识别等步骤，从 CFDI 网站获取药品注册核查公告数据并写入本地数据库。

### B. 整体处理流程

```
1_fetch     → 从 CFDI 网站获取公告列表页，解析总页数
2_download  → 多线程下载所有公告详情页 HTML
3_parse     → 解析 HTML 提取公告结构化数据
4_init      → 初始化数据库表结构
5_load      → 将解析后的数据加载到标准表中
6_merge     → 合并去重，同一公告的多个版本合并
7_archive   → 归档已处理的 HTML 文件
8_backup    → 备份数据库
9_clean     → 清理临时数据
10_report   → 生成统计报告
11_validate → 数据校验
12_monitor  → 监控告警
13_notify   → 通知推送
```

### C. Worker 职责摘要

| Worker | 职责 | 写入方式 |
|--------|------|---------|
| 1_fetch | 获取公告列表页，解析总页数 | — |
| 2_download | 多线程下载公告详情页 HTML | 文件写入 |
| 3_parse | 解析 HTML 提取结构化数据 | 批量 upsert |
| 4_init | 初始化数据库表结构 | DDL |
| 5_load | 数据加载到标准表 | 批量 upsert |
| 6_merge | 合并去重 | 批量更新 |
| 7-13 | 归档、备份、清理、报告、校验、监控、通知 | — |

### D. 文件清单

| 文件 | 主要内容 |
|------|---------|
| `main.py` | 应用编排入口 |
| `config.ini` | 全量配置 |
| `workers/__init__.py` | Worker 注册与延迟导入 |
| `workers/1_fetch/run.py` | 公告列表获取 |
| `workers/2_download/run.py` | 多线程 HTML 下载 |
| `workers/3_parse/run.py` | HTML 解析 |
| `workers/4_init/run.py` | 数据库初始化 |
| `workers/5_load/run.py` | 数据加载 |
| `workers/6_merge/run.py` | 合并去重 |
| `workers/7_archive/run.py` | 归档 |
| `workers/8_backup/run.py` | 备份 |
| `workers/9_clean/run.py` | 清理 |
| `workers/10_report/run.py` | 报告生成 |
| `workers/11_validate/run.py` | 数据校验 |
| `workers/12_monitor/run.py` | 监控告警 |
| `workers/13_notify/run.py` | 通知推送 |