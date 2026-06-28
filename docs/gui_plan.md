# GUI 方案和使用说明

ColorSW GUI 使用 PySide6。界面层只负责收集参数、启动任务和显示日志；核心算法仍然复用现有的 fast、reference、roi、export、inspect 模块。CLI 会继续保留。

## 当前页面

- 快速路线：支持 mp4/npy 输入、输出目录、抽帧数、倒序、class 数量、复用 Lab、中间文件选项。
- 慢速路线：支持 reference/target 的 mp4/npy 输入、抽帧数、倒序、class 数量、复用 Lab、中间文件选项和 smoke test 限制。
- ROI：支持 auto-subject、manual-threshold、class、import-tif 四种方式。
- 导出/检查：支持结果导出、ROI 导出和检查图导出。

## 开发运行

先安装 UI 依赖：

```powershell
pip install -r E:\colorsw\requirements-ui.txt
```

然后运行：

```powershell
python E:\colorsw\gui.py
```

## GUI 打包

```powershell
powershell -ExecutionPolicy Bypass -File E:\colorsw\build_gui_windows.ps1 -Python "C:\Users\mmadoka\AppData\Local\Programs\Python\Python313\python.exe"
```

输出目录：

```text
E:\colorsw\dist\ColorSW-GUI
```

GUI 版和 CLI 版可以并存。CLI 版适合自动化和排错，GUI 版适合普通用户操作。
