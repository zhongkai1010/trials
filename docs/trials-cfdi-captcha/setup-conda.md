# Conda 使用说明

Conda 用来管理 **Python 版本** 和 **虚拟环境**，避免不同项目之间的包互相冲突。本仓库建议在独立环境中安装依赖（例如名为 `captcha_env` 的环境）。

---

## 1. 安装 Conda

任选其一：

- **Miniconda**（体积小，推荐）：<https://docs.conda.io/en/latest/miniconda.html>  
- **Anaconda**（自带较多科学计算包）：<https://www.anaconda.com/download>

安装完成后，打开 **Anaconda Prompt** 或 **PowerShell / CMD**（若安装时勾选了 “Add to PATH”，普通终端也可用 `conda`）。

验证：

```bash
conda --version
```

---

## 2. 创建环境

指定 Python 版本（与本项目 `pyproject.toml` 中 `requires-python` 一致时可用 3.10）：

```bash
conda create -n captcha_env python=3.10 -y
```

- `-n captcha_env`：环境名称，可改成你喜欢的名字。  
- `python=3.10`：该环境里的 Python 版本。

---

## 3. 激活 / 退出环境

**Windows（CMD）**

```bat
conda activate captcha_env
conda deactivate
```

**Windows（PowerShell）**

若首次提示无法运行脚本，可先执行（仅需一次）：

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

然后：

```powershell
conda activate captcha_env
conda deactivate
```

**Linux / macOS**

```bash
conda activate captcha_env
conda deactivate
```

激活成功后，命令行前缀通常会出现 `(captcha_env)`。

---

## 4. 在环境里安装包

激活环境后，优先用 **当前环境里的 `python` 和 `pip`**：

```bash
conda activate captcha_env
python -m pip install -r requirements.txt
```

单独安装示例：

```bash
python -m pip install paddlepaddle paddleocr
```

说明：

- 使用 **`python -m pip`** 可避免装到别的 Python 上。  
- **不要用 Windows 的 `py` 启动器** 跑本项目脚本，除非你确认它指向的就是已激活环境里的解释器；否则容易出现 `ModuleNotFoundError`。

---

## 5. 常用命令

| 操作           | 命令 |
|----------------|------|
| 列出所有环境   | `conda env list` |
| 删除环境       | `conda env remove -n captcha_env` |
| 查看当前 Python | `python -c "import sys; print(sys.executable)"` |
| 导出环境列表   | `conda env export > environment.yml` |
| 从文件创建环境 | `conda env create -f environment.yml` |

仅用 pip 安装的包可另外导出：

```bash
python -m pip freeze > requirements-frozen.txt
```

---

## 6. 与本项目配合

1. `conda activate captcha_env`  
2. 进入项目根目录：`cd D:\projects\cfdi_image_recognition`（按你的实际路径修改）  
3. 安装依赖：`python -m pip install -r requirements.txt`  
4. 运行主程序：`python src\main.py`（按 `README` 中的说明选择 worker）  
5. OCR 测试：`python tests\ocr\test_paddle_ocr_singleton.py`（需已安装 `paddlepaddle`、`paddleocr`）

GPU 版 PyTorch 等请参考项目内 `scripts\cfdi-captcha\install-torch-cu124.bat` 或官方安装页，并在**已激活的同一 conda 环境**中执行对应 `pip` 命令。

---

## 7. 常见问题

**`conda activate` 无效**  
先执行 `conda init powershell` 或 `conda init cmd`，关闭终端再打开；或使用 **Anaconda Prompt**。

**提示 `ModuleNotFoundError: No module named 'xxx'`**  
确认已 `conda activate` 对应环境，并用 `python -m pip install xxx` 安装，再用 **`python`** 运行脚本，不要用错解释器。

**conda 与 pip 混用**  
同一环境里可以混用；优先用 conda 装二进制依赖复杂的包（如部分 CUDA 相关），其余可用 pip。避免在**未激活环境**时直接使用系统全局 `pip`。
