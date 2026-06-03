# trials-spider 项目目录结构

## 📝 项目结构

本项目（trials-spider）的目录结构如下：

```text
trials-spider/
├── README.md              # 项目说明（待创建）
├── LICENSE                # 许可证（待创建）
├── requirements.txt       # 项目依赖
├── pyproject.toml         # 项目配置（依赖、Ruff/Black/isort）
├── pyrightconfig.json     # 类型检查配置
├── .gitignore             # Git 忽略文件配置
├── .idea/                 # PyCharm 项目配置
├── apps/                  # 应用程序目录
│   ├── cde/               # CDE 药品审评中心数据采集
│   │   ├── database/      # 数据库操作模块
│   │   ├── utils/         # 工具函数
│   │   ├── workers/       # 数据处理 workers (16个)
│   │   ├── config.ini     # 配置文件
│   │   ├── constants.py   # 常量定义
│   │   └── main.py        # 入口文件
│   ├── cde_trial/         # CDE 药物临床试验公示平台数据采集
│   │   ├── database/      # 数据库操作模块
│   │   ├── utils/         # 工具函数
│   │   ├── workers/       # 数据处理 workers (10个)
│   │   ├── config.ini     # 配置文件
│   │   ├── constants.py   # 常量定义
│   │   └── main.py        # 入口文件
│   ├── cfdi/              # CFDI 医疗器械技术审评中心数据采集
│   │   ├── database/      # 数据库操作模块
│   │   ├── utils/         # 工具函数
│   │   ├── workers/       # 数据处理 workers (13个)
│   │   ├── config.ini     # 配置文件
│   │   ├── constants.py   # 常量定义
│   │   └── main.py        # 入口文件
│   ├── chictr/            # ChiCTR 中国临床试验注册中心数据采集
│   │   ├── database/      # 数据库操作模块
│   │   ├── utils/         # 工具函数
│   │   ├── workers/       # 数据处理 workers (10个)
│   │   ├── config.ini     # 配置文件
│   │   ├── constants.py   # 常量定义
│   │   └── main.py        # 入口文件
│   ├── institution/       # 机构名称清理与映射
│   │   ├── utils/         # 工具函数
│   │   ├── workers/       # 数据处理 workers (12个)
│   │   └── ...
│   ├── investigator/      # 研究者信息清理与映射
│   │   ├── utils/         # 工具函数
│   │   ├── workers/       # 数据处理 workers (10个)
│   │   └── ...
│   └── region/            # 地区数据采集和标准化
│       ├── database/      # 数据库操作模块
│       ├── utils/         # 工具函数
│       ├── workers/       # 数据处理 workers (5个)
│       └── ...
├── common/                # 公共模块
│   ├── paths.py           # monorepo 根目录与 data/ 路径解析
│   ├── address.py         # 地址处理工具
│   ├── address_region.py  # 地区地址处理
│   ├── address_types.py   # 地址类型定义
│   ├── browser.py         # 浏览器工具
│   ├── browser_asyn.py    # 异步浏览器工具
│   ├── browser_sync.py    # 同步浏览器工具
│   ├── config.py          # 配置工具
│   ├── constants.py       # 常量定义
│   ├── database.py        # 数据库工具
│   ├── file.py            # 文件工具
│   ├── http.py            # HTTP 工具
│   ├── json_utils.py      # JSON 工具
│   ├── log.py             # 日志工具
│   ├── mysql.py           # MySQL 数据库工具
│   ├── str_utils.py       # 字符串工具
│   ├── thread.py          # 线程工具
│   ├── tqdm.py            # 进度条工具
│   └── worker.py          # Worker 基类
├── docs/                  # 文档见 monorepo 根目录 docs/spider/
│   └── 药物临床试验登记填写指南(V2.0版).pdf
├── scripts/               # 见 monorepo scripts/spider/
│   ├── cde/               # CDE 相关脚本
│   ├── chictr/            # ChiCTR 相关脚本
│   ├── cfdi/              # CFDI 相关脚本
│   ├── institution/       # 机构相关脚本
│   └── investigator/      # 研究者相关脚本
└── tests/                 # 测试代码（待完善）
```

## 📂 Monorepo 共享数据目录

trials-spider 作为 `trials/` monorepo 的子模块，运行时数据（SQLite 库、抓取 HTML/JSON 等）统一放在 **monorepo 根目录** `trials/data/`（已在父仓库 `.gitignore` 中忽略）。

| 路径 | 说明 |
| ---- | ---- |
| `trials/data/*.db` | 各数据源 SQLite 库（如 `spider-cde.db`、`trials-spider.db`） |
| `trials/data/cde/`、`cfdi/`、`ctr/` 等 | 各 app 抓取产物目录 |
| `trials/data/region_*` | 行政区划等标准化数据 |

代码中推荐通过 `common.paths.data_dir()` 解析数据目录，避免硬编码绝对路径。MCP SQLite 配置见 monorepo 根目录 `.cursor/mcp.json`（路径相对 `trials/`）。

运行时日志写入本子模块 **`trials-spider/logs/`**（各 app `config.ini` 的 `[log] log_dir` 为 `D:\projects\trials\trials-spider\logs`）。

```text
trials/
├── data/                  # 共享数据（本仓库 gitignore）
├── trials-spider/         # 本子模块
│   └── logs/              # spider 运行日志（子模块 gitignore）
├── docs/spider/
└── scripts/spider/
```

## 📋 项目特点

- ✅ 核心代码模块化（`apps/`、`common/`）
- ✅ 文档见 monorepo 根目录 `docs/spider/`
- ✅ 测试代码独立（`tests/`）
- ✅ 配置文件在各应用目录
- ✅ 依赖管理文件齐全
- ✅ Workers 架构清晰（按数字编号顺序执行）
- ✅ 多数据源支持（CDE、CFDI、ChiCTR）
- ✅ 数据标准化处理（机构、研究者、地区）

## � 应用模块说明

| 模块             | 功能描述                            | Worker 数量 |
| ---------------- | ----------------------------------- | ----------- |
| **cde**          | NMPA 药品审评中心公开信息采集       | 16          |
| **cde_trial**    | CDE 药物临床试验公示平台数据采集    | 10          |
| **cfdi**         | CFDI 医疗器械技术审评中心数据采集   | 13          |
| **chictr**       | ChiCTR 中国临床试验注册中心数据采集 | 10          |
| **institution**  | 机构名称清理与映射                  | 12          |
| **investigator** | 研究者信息清理与映射                | 10          |
| **region**       | 地区数据采集和标准化                | 5           |

## �📅 更新记录

最后更新：2026 年 6 月 3 日

**更新内容**：

- 补充 monorepo 共享数据目录 `trials/data/` 说明
- 与项目实际目录结构保持同步
- 更新 apps/ 目录下的应用模块结构（cde、cde_trial、cfdi、chictr、institution、investigator、region）
- 更新 common/ 目录下的公共模块文件（新增 address.py、address_region.py、address_types.py、json_utils.py、mysql.py）
- 更新 monorepo `docs/spider/`、`scripts/spider/` 目录下的文档
- 添加应用模块说明表格
- 更新项目特点说明
