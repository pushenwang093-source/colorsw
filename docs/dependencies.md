# 依赖说明

ColorSW 后续需要区分开发环境和普通用户环境。开发环境用于修改和测试源码；普通用户环境应通过打包后的程序运行，不要求用户自己安装 Python 和库。

## 核心依赖

核心依赖写在 `requirements.txt` 中：

```powershell
pip install -r E:\colorsw\requirements.txt
```

核心依赖包括 `numpy` 和 `Pillow`。它们足以运行当前的 `.npy` 数据分析、ROI tif 保存、PNG 导出、快速路线和 CPU 版慢速路线。

## 视频相关依赖

如果需要从原始视频读取帧、转换 Lab，或者后续导出 mp4 视频，需要安装视频依赖：

```powershell
pip install -r E:\colorsw\requirements-video.txt
```

该清单在核心依赖基础上增加 `opencv-python`。

## GPU 相关依赖

慢速路线未来可以加入 CuPy/GPU 加速，但 CuPy 必须匹配电脑上的 CUDA 版本，因此没有直接写死在核心依赖里。可参考 `requirements-gpu.txt`，根据 CUDA 版本选择：

```powershell
pip install cupy-cuda12x
```

或：

```powershell
pip install cupy-cuda11x
```

如果没有 NVIDIA 显卡或没有合适 CUDA 环境，软件仍应保留 CPU 路线，只是慢速路线会更慢。

## 项目元信息

`pyproject.toml` 记录了项目名称、版本、Python 版本要求、核心依赖和命令行入口。它主要服务于开发、安装和后续打包准备。

当前入口包括：

```text
colorsw-fast
colorsw-reference
colorsw-roi
colorsw-inspect
colorsw-export
```

在最终交给普通用户之前，建议使用 PyInstaller 把 Python、源码和依赖打包成一个 `ColorSW` 程序文件夹。普通用户使用打包结果，不需要阅读或安装这些依赖清单。
