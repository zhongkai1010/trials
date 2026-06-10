---
name: trials-cfdi-captcha-worker-development
description: 统一 src/workers 下脚本结构。每个文件仅暴露一个对外函数 worker(...)，内部辅助函数必须以下划线开头且放在模块顶层（禁止在 worker 内嵌套 def）。用于创建、重构或评审 worker 文件时。 适用于 `trials-cfdi-captcha/` 目录。
---

# Worker 开发规范

## 适用范围

- 仅适用于 `src/workers` 目录下的 Python 文件。

## 对外函数规范

- 每个 worker 文件只允许一个对外入口函数。
- 对外函数名固定为：`worker(...)`。
- 文件内必须显式声明：`__all__ = ["worker"]`。

## 内部函数规范

- 所有内部辅助函数都必须以下划线开头。
- **禁止在 `worker(...)` 函数体内使用 `def` / `async def` 定义嵌套函数**；可复用逻辑一律提取为**模块顶层**的 `_` 前缀辅助函数（便于测试、折叠与巡检脚本识别）。
- 示例：`_validate_input(...)`、`_build_payload(...)`、`_save_result(...)`。

## main.py 调度规范

- `src/main.py` 只负责决定执行哪些 worker，不写具体业务逻辑。
- `src/main.py` 必须统一解析 `src/config.yaml`，再把配置对象传入 worker。
- 每次创建新的 worker 文件后，必须同步修改 `src/main.py`：
  - 通过 `import_worker` 取得 `xxx_worker`
  - 在 `_WORKER_IDS` 与 `_build_registry` 的配对表中登记同一标识，并在 `src/config.yaml` 的 `workers` 下增加配置块
- 当 worker 文件名带数字前缀（如 `1_download.py`）时，在 `main.py` 中无法用 `from workers.1_download import`，应使用 `importlib.import_module("workers.1_download").worker` 或项目内封装的 `import_worker`。

## 注释与函数设计规范

- 编写 worker 时，关键位置必须增加一行注释说明意图（如核心分支、重试逻辑、关键 I/O）。
- 若逻辑仅有几行且语义清晰（例如简单路径校验、对象构造），不要为了拆分而拆分成独立辅助函数。
- 每个函数应保持单一职责，命名清晰，输入输出边界明确。
- 函数需包含详细注释说明与参数说明（推荐使用 docstring），至少说明：
  - 函数用途
  - 参数含义与类型
  - 返回值含义
  - 可能抛出的关键异常（如有）
- 辅助函数也必须写完整 docstring，并补充最小调用示例（示例可写在 `Examples:` 小节）。
- 当主流程连续调用多个辅助函数时，每个关键调用前应增加单行注释说明该步目的。
- 每个 worker 对外函数 `worker(...)` 必须自行初始化日志，不允许从 `main.py` 或外部传入 logger 参数。
- 每个 worker 必须写入独立日志文件（`logs/<worker_name>.log`）。
- 每个 worker 对外函数入口只接收一个配置对象参数：`worker(config)`。
- 若 worker 内部有明确步骤（如 3 步），每一步开始都必须记录“步骤开始”日志，处理中也要记录关键日志。

## 分步骤日志规范（强制）

- **步骤标题**：统一使用 `utils.logger.log_step(logger, 步骤序号, "简短标题")`，打印格式为 **`步骤N：标题`**（`N` 为阿拉伯数字 `1,2,3…`，冒号为中文全角 **`：`**）。禁止 `【步骤一】`、`步骤1开始`、`步骤1完成`、`步骤2处理中` 等旧写法。
- **步骤内明细**：该步骤下的说明、参数、统计等，一律使用 `utils.logger.log_step_detail(logger, "格式串", *args, level=...)`，在消息前自动加 **两空格** 缩进，便于在日志文件中区分层级。
- **被 worker 调用的工具函数**（如 `utils/file.py`、`utils/request.py`）：若会写 worker 日志，应使用 `log_step_detail`（传入调用方传入的 `logger` 或子 logger），保证与步骤内日志同样带缩进。
- **步骤外**：worker 入口的整体开始/结束一行总结等，仍可用普通 `logger.info(...)`，**不**加步骤前缀、**不**强制缩进。

### `log_step` 与代码折叠（`# region` / `# endregion`）

- 每个 **`log_step(...)` 调用之后**：先 **空一行**，再写 **`# region <与步骤相关的短说明>`**（说明可与 `log_step` 第三个参数标题一致或略写，便于 IDE 折叠）。
- 该步骤对应的全部实现（含从 `config` 读取字段、Path/类型解析、`log_step_detail`、循环、分支、`return` 等）必须写在当步 **`# region` … `# endregion`** 内；**禁止**在 `# endregion` 与下一个 `log_step` 之间写可执行语句（仅允许空行与整行注释 `# ...`）。
- **`worker` 开头至第一个 `log_step` 之前**：仅允许 `logger = init_worker_logger(...)`；不得在此区间写业务逻辑（配置读取须进入步骤 1 的 region）。
- 块末用 **`# endregion`** 结束；再空一行后写下一个 `log_step`（若有）。worker 收尾的整体开始/结束一行总结（`logger.info`）可写在最后一个 `# endregion` 之后，不要求再包一层 region。
- 同一文件内 **`# region` 与 `# endregion` 必须成对出现且数量一致**。
- 参考：`src/workers/1_download.py` 中「配置参数」「拉取验证码图片」等步骤与 `# region` 分段。

## 既有 worker 注册一致性

- 当前存在的 worker（`download`、`yolo_check`、`yolo_prepare`、`yolo_train`、`yolo_validator` 等）必须都在 `src/main.py` 的注册表（`_WORKER_IDS` / `_build_registry`）中登记，且 `src/config.yaml` 的 `workers` 下保留对应配置块。
- 是否执行由命令行选择（如 `python src/main.py yolo_train`），不由各 worker 内的 `enabled` 控制。

## Skill 脚本

- 规则巡检脚本放在 skill 目录下：
  - `.agents/skills/trials-cfdi-captcha-worker-development/scripts/check_worker_rules.py`
- 运行命令：
  - `python .agents/skills/trials-cfdi-captcha-worker-development/scripts/check_worker_rules.py`（在项目根目录执行）

## 自检清单

- 每个 `src/workers/*.py` 是否只有一个对外函数 `worker`。
- 是否设置了 `__all__ = ["worker"]`。
- 辅助函数是否全部以下划线前缀命名，且未在 `worker` 内嵌套 `def` / `async def`。
- `main.py` 是否只做编排与调用，不承载 worker 内部逻辑。
- 新建 worker 后是否已在 `main.py` 注册并与 `config.yaml` 中的键名一致。
- 关键位置是否有必要注释，复杂逻辑是否已拆分为辅助函数。
- 简短清晰逻辑是否避免了过度拆分（无不必要的辅助函数）。
- 函数是否遵循单一职责，并包含用途/参数/返回值的详细说明。
- 辅助函数是否包含参数说明和最小调用示例。
- `download`、`yolo_check`、`yolo_prepare`、`yolo_train` 等是否都已在 `_WORKER_IDS` / `_build_registry` 注册。
- worker 对外函数是否未接收 logger 参数且内部使用独立日志文件。
- worker 对外函数是否统一为单参数 `config`，并由 `main.py` 从 `src/config.yaml` 传入。
- 有步骤的 worker 是否使用 `log_step` / `log_step_detail`，且未出现 `【步骤` 或 `步骤N开始/完成/处理中` 等禁用写法。
- 每个 `log_step` 后是否 **空一行** 再接 `# region`，且全文件 `# region` / `# endregion` 成对。
- `# endregion` 与下一个 `log_step` 之间是否仅有空行/注释，无游离业务代码；第一个 `log_step` 之前是否仅有 logger 初始化。
- `src/config.yaml` 是否包含清晰注释，说明各 worker 配置含义。
