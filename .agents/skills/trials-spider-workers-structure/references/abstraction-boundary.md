# 抽象边界与代码组织

## Worker 文件自包含

一个 `run.py` 应能让人从头到尾读懂该业务流程的完整实现。配置加载、步骤编排、多线程调度、数据写入应在同一文件中可见，避免通过中间基类把业务流程切散。

推荐：

```text
run.py 包含 Config + Worker（含 _execute_steps、_run_thread_fetch、_process_range）
```

避免：

```text
CategoryCleansingWorker(BaseWorker) -> 步骤编排移到基类 -> 子类只剩少量覆盖点
SourceExtractWorker(BaseWorker) -> 子类看不到读取 -> 处理 -> 写入的完整流程
```

## 适合抽象

| 适合 | 不适合 |
| --- | --- |
| 纯数据处理函数（输入到输出，无副作用） | Worker 中间基类 |
| 数据库访问层 Repository | 相似但不完全相同的业务逻辑 |
| 公共配置基类 `DatabaseConfig` / `BrowserConfig` | 仍在验证期的清洗/匹配规则 |
| 已稳定运行 >= 3 个版本且未发生结构性变更的逻辑 | 随验证结果频繁调整的逻辑 |

## 分阶段抽象

1. 各 Worker 独立演进：每个 Worker 自包含，允许独立修改。
2. 识别稳定模式：连续 3 个版本未发生结构性变更的 Worker 组，标记为稳定。
3. 谨慎抽象：仅对稳定 Worker 组提炼公共能力，抽象后运行全量 Pipeline 验证结果一致。

## 当前抽象层级

| 层级 | 内容 | 状态 |
| --- | --- | --- |
| `BaseWorker` | 生命周期、`step()`、`split_task_ranges`、`run_thread_pool`、结果聚合 | 已稳定，可继承 |
| `common/` | 名称规范化、分类、配置加载等 | 已稳定，可调用 |
| `apps/<app>/utils/` | 名称清洗、解析、匹配等纯函数 | 可复用 |
| `database/repositories/` | 表级 CRUD、upsert、批量写入；失败抛异常，不写日志 | 可注入 |

当前不要新增 `CategoryCleansingWorker`、`SourceExtractWorker` 等中间基类。相似 Worker 的步骤编排重复是可接受的，优先换取单文件可读。

## utils 放置原则

纯业务逻辑放在 `apps/<app>/utils/`：

- HTML 解析、名称清洗、文件处理等可以放入 utils。
- utils 不包含线程池、`split_task_ranges`、`with self.step` 编排。
- utils 不写裸 SQL；数据库走 Repository。
- utils 可封装「调用 Repository + 捕获异常 + 记日志」的 Worker 侧兜底逻辑（如 `apps/cde_trial/utils/statistic_insert.py`），但不在 Repository 内打日志。
