# 打包和最小测试

本文档记录 ColorSW 的 Windows 打包准备流程。普通用户最终应使用 `dist\ColorSW` 文件夹中的 `ColorSW.exe`，不需要自己安装 Python 或依赖库。

## 1. 最小测试

在打包前先运行最小测试：

```powershell
python E:\colorsw\self_test.py
```

或使用统一入口：

```powershell
python E:\colorsw\colorsw.py self-test
```

测试内容包括：快速路线一键运行、class ROI 生成、ROI 后结果导出、慢速路线 smoke test。测试输出位于 `E:\colorsw\outputs\self_test`。

正式处理大视频时，如果不需要调试中间结果，可以在 fast 或 reference 命令中加入 `--no-save-intermediates`，减少大型 `.npy/.npz` 文件占用。

## 2. 安装打包依赖

在有网络的打包电脑上运行：

```powershell
pip install -r E:\colorsw\requirements-build.txt
```

该清单包含核心依赖、视频依赖和 PyInstaller。GPU/CuPy 不放进默认打包依赖，避免 CUDA 版本不匹配导致普通打包失败。

## 3. 构建程序文件夹

推荐先使用文件夹模式，而不是单文件 exe。文件夹模式更容易排错，也更适合包含 NumPy、Pillow、OpenCV 这类依赖。

```powershell
powershell -ExecutionPolicy Bypass -File E:\colorsw\build_windows.ps1
```

如果需要脚本自动安装依赖：

```powershell
powershell -ExecutionPolicy Bypass -File E:\colorsw\build_windows.ps1 -InstallDependencies
```

构建完成后，程序位于：

```text
E:\colorsw\dist\ColorSW\ColorSW.exe
```

本项目当前实际使用的 Python 3.13 打包命令为：

```powershell
powershell -ExecutionPolicy Bypass -File E:\colorsw\build_windows.ps1 -Python "C:\Users\mmadoka\AppData\Local\Programs\Python\Python313\python.exe"
```

这条命令会读取 `ColorSW.spec`，清理旧构建，并重新生成 `E:\colorsw\dist\ColorSW`。

## 4. 打包后测试

打包完成后运行：

```powershell
E:\colorsw\dist\ColorSW\ColorSW.exe --help
```

查看版本：

```powershell
E:\colorsw\dist\ColorSW\ColorSW.exe --version
```

然后至少测试一次：

```powershell
E:\colorsw\dist\ColorSW\ColorSW.exe self-test --root E:\colorsw
```

这里仍然使用 `E:\colorsw\data\sample` 中的样例数据。若要把样例数据也随程序分发，需要另外决定数据体积和授权方式。

## 5. 当前限制

当前慢速路线默认是 CPU 版本，适合功能验证，但正式全图运行会慢。后续可以新增 GPU 后端，再制作单独的 GPU 版打包说明。
