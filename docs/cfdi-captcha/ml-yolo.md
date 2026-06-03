# YOLO（Ultralytics）安装、标注与使用

本仓库使用 **Ultralytics YOLO**（如 YOLOv8）做验证码区域的检测；训练、验证下载推理、切图分别对应 **`yolo_train`**、**`yolo_validator`**、**`yolo_slicer`** worker。数据布局由 **`yolo_train`** 根据模板 **`src/config/train-data.yaml`** 生成 **`train-data-<时间戳>.yaml`**（其中 `path` 指向 `prepare_dir` 下最新子目录）。

---

## 一、安装

### 1. 环境要求

- **Python 3.10**（与 `pyproject.toml` 中 `requires-python` 一致）。
- 建议在 Conda 虚拟环境中操作，参见 **`setup-conda.md`**。

### 2. 安装本项目依赖（含 Ultralytics）

在项目根目录执行：

```bash
pip install -U pip
pip install -e .
```

或至少安装：

```bash
pip install ultralytics opencv-python pyyaml tqdm
```

### 3. PyTorch（CPU / GPU）

Ultralytics 依赖 **PyTorch**。仅 CPU 时一般随 `ultralytics` 会装到可用版本；**NVIDIA GPU** 建议按官方说明安装带 CUDA 的 PyTorch，例如：

```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
```

具体以 [PyTorch 官网](https://pytorch.org/get-started/locally/) 为准。本项目亦提供脚本 **`scripts/cfdi-captcha/install-torch-cu124.bat`**（在已激活环境中运行）。

### 4. 验证

```bash
python -c "from ultralytics import YOLO; import torch; print('YOLO OK', torch.cuda.is_available())"
```

首次训练或推理时，Ultralytics 可能自动下载 **`yolov8n.pt`** 等权重，需网络畅通；也可提前将 `.pt` 放到配置中的 **`data/yolo_weights`**（见 `src/config.yaml` 里 `workers.yolo_train.model_path`）。

---

## 二、标注

### 1. YOLO 检测标签格式

每张图片对应一个同名的 **`*.txt`** 标签文件，与图片放在同一目录或按约定放在 `labels` 目录（本仓库 **`yolo_prepare`** 后为 **`images` 与 `labels` 并列**）。

每行一条目标：

```text
<class_id> <x_center> <y_center> <width> <height>
```

- 五个数均为 **相对整图宽高归一化** 的浮点数，取值范围约 **0～1**。  
- **class_id**：整数，从 **0** 开始。  
- 本仓库 **`src/config/train-data.yaml`** 当前为 **单类**：`nc: 1`，`names: 0: font`，因此框的类别应写 **`0`**。

示例（一行一个框）：

```text
0 0.512 0.483 0.18 0.22
```

### 2. 目录结构（与 train-data.yaml 对齐）

`train-data.yaml` 中（默认）：

```yaml
path: data/yolo_prepare/202603281213
train: train/images
val: val/images
```

（`path` 需与 **`yolo_prepare`** 日志中的本次输出目录一致。）

则 Ultralytics 会在 `path` 下寻找与 `train/images`、`val/images` 对应的 **`labels`**：

- 训练集图片：`data/yolo_prepare/<时间戳>/train/images/*.jpg`  
- 训练集标签：`.../train/labels/*.txt`（与图片 **同名**）  
- 验证集：`.../val/images/` 与 `.../val/labels/` 同理。

**注意**：标签中的文件名（不含扩展名）必须与图片一致。

### 3. 推荐标注工具

任选其一即可，导出时选择 **YOLO** 格式：

| 工具 | 说明 |
|------|------|
| [LabelImg](https://github.com/HumanSignal/labelImg) | 经典，支持 YOLO txt 导出。 |
| [X-AnyLabeling](https://github.com/CVHub520/X-AnyLabeling) | 集成多种模型，可导出 YOLO。 |
| [CVAT](https://www.cvat.ai/) | 适合批量协作，导出 YOLO 检测格式。 |
| Roboflow | 在线标注与导出 YOLO 数据集。 |

标注时注意：

- 框要紧贴目标文字/点击区域（按你的任务定义一致即可）。  
- 类别名在工具里可写 `font`，导出为 **id 0** 与 `train-data.yaml` 一致即可。  
- 导出后检查 **`images` / `labels` 是否一一对应**，无标签的图会导致训练异常或需过滤。

### 4. 在本项目中的前置流程

通常顺序为：

1. **`download`**：拉取原始图。  
2. **`yolo_check`**：在下载根目录下取最新 batch 的 `background`，做 jpg/txt 成对检查并删孤立文件。  
3. **`yolo_prepare`**：从 `data/download` 最新 batch 的 `background` 读取成对 jpg/txt，**复制**到 `data/yolo_prepare/<YYYYMMDDHHmm>/train|val` 下的 `images` 与 `labels`。  
4. **`yolo_train`**：取 `prepare_dir` 下 **mtime 最新** 子目录，在 `config_dir` 生成 **`train-data-<该子目录名>.yaml`**（`path` 为该目录的绝对路径），再训练。

**核心原则**：执行 **`yolo_train`** 前，`yolo_prepare` 已写出成对的 **`train/images` 与 `train/labels`**（及 val）。

---

## 三、使用（训练 / 推理 / 切图）

以下均在 **项目根目录** 执行，且已激活安装好依赖的环境。

### 1. 检查数据配置

- **模板**：编辑 **`src/config/train-data.yaml`** 中的 **`train` / `val` / `nc` / `names`**（`path` 可由 **`yolo_train`** 自动生成覆盖，模板里可保留占位）。  
- **类别**：`names` 与标签中的 **class_id** 一致。

训练超参（`epochs`、`batch`、`device`、`model_path`、`project`、`prepare_dir`、`config_dir` 等）在 **`src/config.yaml` → `workers.yolo_train`**。

### 2. 启动训练

```bash
python src/main.py yolo_train
```

或先 `python src/main.py`，在提示中输入 **`yolo_train`** 对应序号。

训练逻辑概要（见 `src/workers/4_yolo_train.py`）：

- 在 **`prepare_dir`**（默认 `data/yolo_prepare`）下取最新子目录作为数据集根。  
- 在 **`config_dir`** 生成 **`train-data-<子目录名>.yaml`**。  
- 从 **`model_path`**（默认 `data/yolo_weights`）解析初始权重；**`project`** 默认 **`data/yolo_models`**。  
- 结束后将 **`best.pt` / `last.pt`** 复制到 **`model_path/<训练开始时间戳>/`**。

**GPU**：在 `workers.yolo_train.device` 中设为 **`0`** 等；无 GPU 时改为 **`cpu`**。

### 3. 验证（拉取验证码 + 整图检测）

```bash
python src/main.py yolo_validator
```

在 **`validator_dir`**（默认 `data/yolo_validator`）下创建 **`/<YYYYMMDDHHmm>/pending`** 与 **`/result`**，按 **`download_count`** 拉取验证码并只将 **background** 存为 `pending/<id>.jpg`，再对 `pending` 做 **`predict`**，可视化等输出写入 **`result`**。配置见 **`workers.yolo_validator`**（`model_path`、`download_count`、`interval_seconds`、`conf`、`save` 等）。

### 4. 按检测框切图（下载 + 裁切）

```bash
python src/main.py yolo_slicer
```

在 **`slicer_dir`**（默认 `data/yolo_slicer`）下创建 **`/<YYYYMMDDHHmm>/pending`** 与 **`/result`**：按 **`download_count`** 将验证码 **background** 存为 **`pending/1.jpg`…**，再 **predict** 并按框裁切，**扁平**写入 **`result/1.jpg`、`2.jpg`…**（不按原文件名建子目录）。配置见 **`workers.yolo_slicer`**（`slicer_dir`、`download_count`、`interval_seconds`、`model_path`、`conf`、`padding_px`、`padding_ratio` 等）。

### 5. 常见问题

| 现象 | 处理方向 |
|------|----------|
| `CUDA device` 报错 | 安装 GPU 版 PyTorch，或把 `device` 改为 **`cpu`**。 |
| 找不到 `best.pt` | 确认 `data/yolo_weights` 下已有训练产物，或先用根目录 **`yolov8n.pt`** 做首次训练。 |
| 训练报数据路径错 | 确认已执行 **`yolo_prepare`**；检查生成的 **`train-data-*.yaml`** 中 `path` 与 `train`/`val` 相对路径，以及 `images`/`labels` 是否同名成对。 |
| 类别数不一致 | `nc`、`names` 与标签里最大 `class_id+1` 一致。 |

---

## 四、延伸阅读

- Ultralytics 文档：<https://docs.ultralytics.com/>  
- 本项目总览：**`README.md`**  
- Conda：**`setup-conda.md`**
