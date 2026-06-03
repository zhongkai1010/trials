# PaddleOCR 使用说明（与本仓库）

本仓库主依赖见 **`pyproject.toml`**，**未**将 `paddlepaddle` / `paddleocr` 列为默认依赖；OCR 相关实验在 **`tests/ocr/`** 中，需你在当前 Python 环境中**单独安装**后再运行。

---

## 1. 环境与安装

- **Python 3.10** 与 Conda 用法见 **`setup-conda.md`**。  
- 安装时务必在**已激活**的环境中执行，并优先使用 **`python -m pip`**，避免装到其它解释器；运行脚本时也用同一环境下的 **`python`**（不要用未对齐环境的 **`py`** 启动器）。

**CPU 版（常见）**

```bash
python -m pip install -U paddlepaddle paddleocr
```

**GPU 版**（需与本机 CUDA 版本匹配的轮子，以 [PaddlePaddle 安装页](https://www.paddlepaddle.org.cn/install/quick) 为准）示例：

```bash
python -m pip install -U paddlepaddle-gpu paddleocr
```

安装完成后可快速自检：

```bash
python -c "from paddleocr import PaddleOCR; print('PaddleOCR OK')"
```

---

## 2. 本仓库中的示例脚本

路径：**`tests/ocr/test_paddle_ocr_singleton.py`**

作用：读取 **`tests/ocr/images/`** 下图片，经 **HSV 掩膜 + 形态学 + 反色留白** 预处理后，调用 **PaddleOCR** 做检测与识别；适合验证码类**彩字、浅底**场景的试验。

运行（项目根目录）：

```bash
python tests/ocr/test_paddle_ocr_singleton.py
```

若首次启动时**检查模型源较慢**，可先设置环境变量再运行（Windows PowerShell 示例）：

```powershell
$env:PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK="True"
python tests/ocr/test_paddle_ocr_singleton.py
```

---

## 3. 示例中的模型与构造参数

脚本内 **`PaddleOCR(...)`** 当前配置（随代码演进可能变化，以源文件为准）：

- **检测**：`PP-OCRv4_mobile_det`  
- **识别**：`PP-OCRv5_server_rec`  
- 关闭文档类能力以减轻开销：`use_doc_orientation_classify=False`、`use_doc_unwarping=False`、`use_textline_orientation=False`  

新版 API 使用 **`predict(...)`** 返回结构化结果（含 `rec_texts`、`rec_scores`、`dt_polys` 等）。检测阈值在 **`predict`** 调用处可再覆盖（如 `text_det_thresh`、`text_det_box_thresh`、`text_det_unclip_ratio`）。

当**有检测框但识别文本为空**时，脚本会尝试通过内部管线 **`text_rec_model`** 对**整图**做一次识别（适合单字占满切片的图）。实现细节见 **`tests/ocr/test_paddle_ocr_singleton.py`** 中的 `_print_full_image_rec`。

---

## 4. 与主程序 worker 的关系

**`src/workers/7_ocr.py`** 当前仅做**图片扫描与复制**，**不调用** PaddleOCR。若将来在 worker 中集成推理，可复用本测试脚本中的预处理与 `PaddleOCR` / `predict` 调用模式，并注意**单例加载模型**以避免重复初始化。

---

## 5. 版本与接口变更

PaddleOCR 大版本升级后，类名、参数名（如旧版 `ocr()`、`use_angle_cls` 等）可能变化；请以当前安装的 **`paddleocr`** 包与 [PaddleOCR 官方文档](https://www.paddleocr.ai/) 为准。若示例脚本报错，先对齐 **Python 版本**与 **`paddleocr` / `paddlepaddle` 版本**，再查发行说明。

---

## 6. 自定义模型

使用自训练或官方其它权重时，需查阅当前版本 **`PaddleOCR`** 构造函数是否支持替换检测/识别模型路径或名称。训练与导出流程见 **`ocr-paddleocr-training.md`**。

---

## 7. 相关链接

- [PaddleOCR 官网文档](https://www.paddleocr.ai/)  
- [PaddlePaddle 安装](https://www.paddlepaddle.org.cn/install/quick)  
- **`setup-conda.md`**：环境与 `pip` 使用约定  
