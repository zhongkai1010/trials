# LabelImg：启动、快捷键与设置

[LabelImg](https://github.com/HumanSignal/labelImg) 是常用的本地图像检测标注工具，可导出 **YOLO** 文本格式。与本仓库数据约定一致时，请同时阅读 **`ml-yolo.md`**（标签格式、`train/images` 与 `train/labels` 同名配对、`src/config/train-data.yaml` 中单类 **`font` → id `0`** 等）。

> LabelImg 官方仓库已并入 Label Studio 生态，维护节奏可能放缓；若快捷键与菜单与下文不一致，以本机安装的 **Help** 菜单或界面提示为准。

---

## 一、环境建议

- **Python 3.10**（与 `pyproject.toml` 中 `requires-python` 一致），建议在已激活的 Conda 环境中安装与运行，参见 **`setup-conda.md`**。
- Windows 下请用 **`python -m pip`** 安装，并用同一环境中的 **`python`** 启动，避免与系统其它 Python 混用。

---

## 二、安装与启动

### 1. 安装

```bash
python -m pip install -U labelImg
```

（PyPI 包名一般为 **`labelImg`**；若提示找不到包，可尝试 `pip search` 或查看 [PyPI labelImg](https://pypi.org/project/labelImg/)。）

### 2. 启动方式

任选其一（均在已激活、已安装该包的环境中执行）：

| 方式 | 命令 |
|------|------|
| 控制台入口脚本（推荐） | `labelImg` |
| 未加入 PATH 时 | 使用当前环境 **`Scripts\labelImg.exe`**（Windows）或 `Scripts/labelImg`（Linux/macOS） |

> `pip install labelImg` 安装的包 **没有** `python -m labelImg` 入口；请勿依赖该写法。

可选：启动时直接打开图片目录（路径按本机修改）：

```bash
labelImg "D:\path\to\data\yolo_prepare\<时间戳>\train\images"
```

或先启动，再用 **File → Open Dir**（或快捷键 **Ctrl+U**）打开 `images` 目录。

### 3. 从源码运行（可选）

若需使用 GitHub 最新代码：

```bash
git clone https://github.com/HumanSignal/labelImg.git
cd labelImg
python -m pip install -r requirements/requirements-linux-python3.txt  # 按官方说明选对应 requirements
python labelImg.py
```

具体依赖文件以仓库 **`README`** 为准。

---

## 三、与本项目对齐的相关设置

### 1. 导出格式选 YOLO

- 左侧面板或菜单中将保存格式设为 **YOLO**（不要选 Pascal VOC / CreateML，除非你会再转换）。
- YOLO 模式下，每张图会生成同名 **`*.txt`**，内容为 `class_id x_center y_center width height`（归一化），与 **`ml-yolo.md`** 一致。

### 2. 类别与 `classes.txt`

- 本仓库当前 **`train-data.yaml`** 为 **单类**：名称 **`font`**，**class_id = 0**。
- LabelImg 会在标注目录生成或依赖 **`classes.txt`**，每行一个类名；单类时可为：

  ```text
  font
  ```

- 多类时行序决定 id：第一行 → 0，第二行 → 1，……；需与 `train-data.yaml` 里 `names` 一致。

### 3. 图片目录与标签保存目录

- **打开目录**：指向 **`.../train/images`** 或 **`.../val/images`**（与 `train-data.yaml` 中 `train`、`val` 一致）。
- **默认保存目录**（标签输出位置）：设为同 split 下的 **`labels`**，例如：
  - `data/yolo_prepare/<时间戳>/train/images` ↔ `.../train/labels`
  - `data/yolo_prepare/<时间戳>/val/images` ↔ `.../val/labels`
- 菜单 **File → Change default saved Annotation dir**（或 **Ctrl+R**）可指定标签目录，避免 txt 与 jpg 混在同一文件夹（若你希望严格 `images`/`labels` 分离，务必改保存目录到 **`labels`**）。

### 4. 自动保存与效率

- 建议开启 **自动保存**（常见位置：**View → Auto Save mode** 或类似选项），减少漏存。
- 切换图片前确认当前图已保存（未开自动保存时多用 **Ctrl+S**）。

### 5. 与流水线衔接

标注完成后：保证 **`images` 与 `labels`  basename 一一对应**，再执行本仓库的 **`yolo_check`** / **`yolo_prepare`** / **`yolo_train`** 等步骤；细节见 **`ml-yolo.md`**「目录结构」与「在本项目中的前置流程」。

---

## 四、常用快捷键（参考）

以下为本仓库作者整理的主流 LabelImg 键位；若与你安装的版本不符，以软件内 **Help** 或菜单说明为准。

| 快捷键 | 作用 |
|--------|------|
| **W** | 创建矩形框（进入画框） |
| **D** | 下一张图 |
| **A** | 上一张图 |
| **Del** | 删除当前选中的框 |
| **Ctrl+S** | 保存当前标注 |
| **Ctrl+Shift+S** | 另存标注 |
| **Ctrl+U** | 打开目录（加载文件夹内图片） |
| **Ctrl+R** | 更改默认标签保存目录 |
| **Ctrl+O** | 打开单张图片 |
| **Ctrl+Shift+O** | 打开已有标注文件 |
| **Ctrl+D** | 复制当前标签与框（若版本支持） |
| **Space** | 标记/验证当前图（部分版本为「困难」或已检查，以实际为准） |
| **方向键** | 微调选中框位置（部分版本支持） |
| **Ctrl + 滚轮** | 缩放画布（常见） |

画框时：一般 **左键拖拽** 绘制，**右键** 或列表可改类别名。

---

## 五、相关链接

- [HumanSignal/labelImg（GitHub）](https://github.com/HumanSignal/labelImg)
- 本仓库：**`ml-yolo.md`**（YOLO 格式与 `train-data.yaml`）
- 本仓库：**`setup-conda.md`**（环境）
