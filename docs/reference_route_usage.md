# 通用非匀速路线运行说明

通用非匀速路线适用于变速前进、暂停、终止、后退等复杂反应进程。它先从参考 Lab 数据建立颜色参考轨迹管，再把目标 Lab 数据中的每个像素匹配到参考状态，并用 Viterbi 路径优化得到每个像素随时间变化的反应进程。

当前第一版是 CPU 可运行版本，优先保证逻辑完整和可打包。它会比快速匀速路线慢很多。后续可以在同一接口下加入 CuPy/GPU 后端。

`reference` 和 `target` 都可以是已经转换好的 Lab `.npy`，也可以是 `.mp4`、`.avi`、`.mov` 等视频文件。若输入是视频，软件会先抽帧转换为 Lab `.npy`，保存到输出目录的 `intermediate` 文件夹，再继续慢速路线。

## 配置文件方式

建议先用配置文件运行小规模 smoke test：

```powershell
python E:\colorsw\run_reference.py --config E:\colorsw\configs\reference_route.example.json
```

示例配置里的 `max_pixels_per_class` 只处理每个 class 的前 1000 个像素，用于快速检查流程。正式运行时可以删除这个字段或设为 `null`，但运行时间和输出文件会显著增加。

默认会保存中间文件，方便检查 Viterbi 路径和参考轨迹。如果只想保留最终 `state_heatmaps.npy` 和 `target_class_map.npy`，可以加入：

```powershell
--no-save-intermediates
```

这样不会保存 `reference_tube.npy` 和 `path_shards` 分片文件，能明显减少磁盘占用。

## 命令行方式

```powershell
python E:\colorsw\run_reference.py --reference E:\colorsw\data\sample\0.25c_dis_fin_nofixed_small.npy --target E:\colorsw\data\sample\0.25c_dis_fin_nofixed_small.npy --output E:\colorsw\outputs\demo_reference --classes 4 --pixel-batch-size 1000
```

如果输入为视频，可以使用：

```powershell
python E:\colorsw\run_reference.py --reference E:\reference_video.mp4 --target E:\target_video.mp4 --output E:\colorsw\outputs\demo_reference_video --reference-frames 200 --target-frames 200 --classes 4
```

如果某个视频需要倒序解释反应进程，可以加入 `--reference-reverse` 或 `--target-reverse`。

如果视频已经转换过一次，输出目录下存在 `intermediate\reference_lab_frames.npy` 或 `intermediate\target_lab_frames.npy`，可以加入：

```powershell
--reuse-lab
```

这样会跳过已经存在的视频转 Lab 中间文件。

## 当前输出

输出目录中会生成 `reference_tube.npy`、`target_class_map.npy`、`state_heatmaps.npy`、`reference_route_settings.json`，以及 `path_shards` 子目录。`state_heatmaps.npy` 的形状为 `(帧数, 高度, 宽度)`，保存每个像素在每帧上的反应进程值。
