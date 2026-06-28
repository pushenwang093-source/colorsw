# 快速匀速路线运行说明

快速匀速路线适用于反应进程单调、近似匀速前进的情况。当前入口支持已经转换好的 Lab `.npy` 文件，文件形状应为 `(帧数, 高度, 宽度, 3)`。

入口也支持直接读取视频文件。若输入是 `.mp4`、`.avi`、`.mov` 等视频格式，软件会先均匀抽帧并转换成 Lab `.npy`，保存到输出目录的 `intermediate\input_lab_frames.npy`，然后继续执行快速路线。

## 命令行方式

在开发环境中，可以运行：

```powershell
python E:\colorsw\run_fast.py --input E:\colorsw\data\sample\0.25c_dis_fin_nofixed_small.npy --output E:\colorsw\outputs\demo_fast --classes 4 --batch-size 20000 --no-video
```

其中 `--classes` 可以设为 1 到 5。设为 1 时表示不按亮度分组；默认建议使用 4，以兼容现有研究流程。`--no-video` 表示只保存数值结果，不导出热图视频；如果当前环境没有 OpenCV，也应先使用这个选项。

默认会保存中间文件，方便检查和调试。如果只想保留最终热图矩阵、分类图和整体曲线，可以加入：

```powershell
--no-save-intermediates
```

这样不会保存较大的 `local_delta_by_class.npy` 和 `mapped_by_class.npy`。

如果输入是视频，可以运行：

```powershell
python E:\colorsw\run_fast.py --input E:\your_video.mp4 --output E:\colorsw\outputs\demo_video_fast --frames 200 --classes 4 --no-video
```

如果视频需要倒序解释反应进程，可以加入：

```powershell
--reverse
```

如果视频已经转换过一次，输出目录下存在 `intermediate\input_lab_frames.npy`，可以加入：

```powershell
--reuse-lab
```

这样会跳过视频转 Lab，直接复用已有中间文件。

## 配置文件方式

也可以使用 JSON 配置文件：

```powershell
python E:\colorsw\run_fast.py --config E:\colorsw\configs\fast_route.example.json
```

配置文件中的主要字段包括：`input`、`output`、`classes`、`batch_size` 和 `render_video`。这种方式更接近未来软件的一键运行模式，用户不用手动记住长命令。

## 当前输出

一次完整运行会在输出目录中生成 `class_map.npy`、`class_means.npy`、`global_delta_by_class.npy`、`local_delta_by_class.npy`、`mapped_by_class.npy` 和 `progress_heatmaps.npy`。如果启用视频导出且环境中有 OpenCV，还会生成 `progress_heatmap.mp4`。

## 快速检查

运行完成后，可以导出几帧热图 PNG 和若干像素点的进程曲线：

```powershell
python E:\colorsw\inspect_fast.py --output E:\colorsw\outputs\demo_fast
```

默认会导出首帧、中间帧和末帧热图，并从不同 class 中自动选择几个像素点导出进程曲线。也可以手动指定：

```powershell
python E:\colorsw\inspect_fast.py --output E:\colorsw\outputs\demo_fast --frames 0,5,10,19 --points "100,100;300,200"
```
