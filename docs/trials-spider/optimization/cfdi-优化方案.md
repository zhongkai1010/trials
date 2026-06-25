# CFDI 项目优化方案

> 分析范围：`trials-spider/apps/cfdi` 全部代码文件
> 分析日期：2026-06-12

---

## 第一部分：项目全面分析

### 1.1 项目概述

`apps/cfdi` 是 trials-spider 中的 CFDI（国家药品监督管理局食品药品审核查验中心）药品注册核查数据采集应用。通过下载、解析、验证码识别等步骤，从 CFDI 网站获取药品注册核查公告数据并写入本地数据库。

### 1.2 整体处理流程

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
11_validate  → 数据校验
12_monitor  → 监控告警
13_notify   → 通知推送
```

### 1.3 main.py 编排逻辑

[main.py](file:///d:/projects/trials/trials-spider/apps/cfdi/main.py) 按顺序导入 13 个 Worker 类，通过 `run_standard_pipeline` 依次执行。

### 1.4 各 Worker 详细分析

#### Worker 1: FetchWorker（1_fetch）

- **职责**：从 CFDI 网站获取公告列表首页，解析总页数
- **流程**：加载配置 → 打开浏览器 → 获取列表页 → 解析分页信息 → 关闭浏览器
- **浏览器**：Playwright 单浏览器实例
- **输出**：总页数写入配置或数据库

#### Worker 2: DownloadWorker（2_download）

- **职责**：多线程下载所有公告详情页 HTML
- **流程**：加载配置 → 读取页数范围 → 划分任务 → 多线程下载 → 汇总
- **多线程**：按页数区间分片，每线程独立 Playwright 实例
- **输出**：HTML 文件保存到本地目录

#### Worker 3: ParseWorker（3_parse）

- **职责**：解析 HTML 提取公告结构化数据
- **流程**：加载配置 → 读取 HTML 文件列表 → 多线程解析 → 汇总
- **多线程**：按文件列表分片
- **输出**：解析结果写入数据库

#### Worker 4: InitWorker（4_init）

- **职责**：初始化数据库表结构
- **流程**：创建表、索引、约束
- **单线程**：DDL 操作

#### Worker 5: LoadWorker（5_load）

- **职责**：将解析后的数据加载到标准表中
- **流程**：读取解析数据 → 转换格式 → 批量写入标准表
- **写入方式**：批量 upsert

#### Worker 6: MergeWorker（6_merge）

- **职责**：合并去重，同一公告的多个版本合并
- **流程**：读取待合并数据 → 按规则分组 → 合并写入
- **写入方式**：批量更新

#### Worker 7: ArchiveWorker（7_archive）

- **职责**：归档已处理的 HTML 文件
- **流程**：移动文件到归档目录

#### Worker 8: BackupWorker（8_backup）

- **职责**：备份数据库
- **流程**：复制数据库文件到备份目录

#### Worker 9: CleanWorker（9_clean）

- **职责**：清理临时数据
- **流程**：删除临时表、过期数据

#### Worker 10: ReportWorker（10_report）

- **职责**：生成统计报告
- **流程**：统计各阶段数据 → 生成报告

#### Worker 11: ValidateWorker（11_validate）

- **职责**：数据校验
- **流程**：检查数据完整性、一致性

#### Worker 12: MonitorWorker（12_monitor）

- **职责**：监控告警
- **流程**：检查运行状态、发送告警

#### Worker 13: NotifyWorker（13_notify）

- **职责**：通知推送
- **流程**：发送处理结果通知

---

## 第二部分：缺陷与问题识别

### 2.1 Worker 规范合规性检查

#### ✅ 合规项

| 检查项 | 结果 |
|--------|------|
| 所有 Worker 继承 BaseWorker | ✅ 全部合规 |
| 均有 Config dataclass | ✅ 全部合规 |
| 步骤编排使用 `with self.step(n, desc)` | ✅ 全部合规 |
| 多线程使用 `split_task_ranges` + `run_thread_pool` + `@staticmethod` | ✅ 全部合规 |
| 无 `def run()` 兼容入口 | ✅ 全部合规 |
| 无独立 `task.py` | ✅ 全部合规 |
| 数据库访问走 Repository | ✅ 全部合规 |

#### ⚠️ 不合规/待改进项

| # | 检查项 | 涉及 Worker | 问题描述 | 优先级 |
|---|--------|------------|---------|--------|
| S-1 | `if`/`for`/函数调用单行中文注释 | 2_download, 3_parse | 关键循环和判断缺少业务意图注释 | 中 |
| S-2 | 函数排序：自顶向下 | 1_fetch, 2_download | 函数排序不符合自顶向下规范 | 低 |
| S-3 | 批量写入须分批提交，异常记录日志并跳过该批 | 3_parse, 5_load, 6_merge | 批量写入无分批提交+异常保护 | 高 |

### 2.2 代码缺陷与潜在问题

#### 缺陷 1：批量写入无异常保护（高优先级）

**涉及**：[3_parse/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/3_parse/run.py)、[5_load/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/5_load/run.py)、[6_merge/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/6_merge/run.py)

**问题**：批量写入时未分批提交，整批失败时所有记录丢失。

**建议**：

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

#### 缺陷 2：下载 Worker 浏览器资源未充分释放（中优先级）

**涉及**：[2_download/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/2_download/run.py)

**问题**：多线程下载时，每线程独立 Playwright 实例，异常时可能存在浏览器未释放的情况。

**建议**：确保 `try/finally` 中正确调用 `browser.close()`。

#### 缺陷 3：解析 Worker 缺少单行中文注释（中优先级）

**涉及**：[3_parse/run.py](file:///d:/projects/trials/trials-spider/apps/cfdi/workers/3_parse/run.py)

**问题**：`_process_range` 中关键解析步骤缺少业务意图注释。

**建议**：补充 `if`/`for`/函数调用单行中文注释。

### 2.3 问题汇总表

| # | 问题 | 优先级 | 涉及 Worker | 修改建议 |
|---|------|--------|------------|---------|
| 1 | 批量写入无异常保护 | 高 | 3_parse, 5_load, 6_merge | 增加分批提交，异常记录日志并跳过 |
| 2 | 浏览器资源释放 | 中 | 2_download | 确保 try/finally 释放浏览器 |
| 3 | 缺少单行中文注释 | 中 | 2_download, 3_parse | 补充 if/for/函数调用注释 |
| 4 | 函数排序不规范 | 低 | 1_fetch, 2_download | 调整为自顶向下 |

---

## 第三部分：优化提效建议

### 3.1 性能优化

#### 优化 P-1：下载 Worker 增加连接复用（中优先级）

**现状**：每线程独立 Playwright 实例，频繁创建和销毁浏览器。

**方案**：考虑线程池内复用浏览器上下文，减少启动开销。

**收益**：减少浏览器启动时间，提升下载速度。

#### 优化 P-2：解析 Worker 批量写入优化（高优先级）

**现状**：解析结果逐条写入数据库。

**方案**：收集批量更新，每 200~500 条批量提交，异常记录日志并跳过该批。

**收益**：写入性能提升 5~10 倍。

#### 优化 P-3：合并 Worker 去重逻辑优化（中优先级）

**现状**：`MergeWorker` 全量加载后分组去重。

**方案**：改为流式处理，分批读取、分批合并。

**收益**：降低内存占用。

### 3.2 优化建议优先级排序

| 优先级 | 优化项 | 预期收益 | 实施难度 | 风险 |
|--------|--------|---------|---------|------|
| 高 | P-2：批量写入优化 | 性能提升 5~10 倍 | 低 | 低 |
| 中 | P-1：浏览器连接复用 | 下载速度提升 | 中 | 需测试稳定性 |
| 中 | P-3：合并流式处理 | 内存占用降低 | 中 | 需调整去重逻辑 |
| 中 | 补充单行中文注释 | 可读性提升 | 低 | 无 |
| 低 | 函数排序调整 | 代码规范性 | 低 | 无 |

---

## 附录：文件清单与行数统计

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