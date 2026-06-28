# 结果导出说明

`export_result.py` 用于把快速路线或通用非匀速路线的热图矩阵导出成用户查看的结果。ROI 只在这一步生效，不改变前面的中间计算结果。

## 快速路线结果导出

```powershell
python E:\colorsw\export_result.py --output E:\colorsw\outputs\demo_fast --export-dir E:\colorsw\outputs\export_fast_roi --roi E:\colorsw\outputs\roi_class_2_3.tif
```

该命令会读取 `progress_heatmaps.npy`，应用 ROI，然后导出 `masked_heatmaps.npy` 和默认三帧 PNG。

## 慢速路线结果导出

```powershell
python E:\colorsw\export_result.py --output E:\colorsw\outputs\demo_reference_smoke --export-dir E:\colorsw\outputs\export_reference_roi --route reference --roi E:\colorsw\outputs\roi_class_2_3.tif
```

该命令会读取 `state_heatmaps.npy`，应用 ROI，然后导出同样格式的结果。

## 选择帧

默认导出首帧、中间帧和末帧。也可以指定：

```powershell
python E:\colorsw\export_result.py --output E:\colorsw\outputs\demo_fast --export-dir E:\colorsw\outputs\export_fast_frames --frames 0,5,10,19
```

如果需要导出每一帧 PNG：

```powershell
python E:\colorsw\export_result.py --output E:\colorsw\outputs\demo_fast --export-dir E:\colorsw\outputs\export_fast_all_png --png-all
```

## 输出文件

导出目录中会包含 `masked_heatmaps.npy`、`png_frames` 文件夹和 `export_metadata.json`。其中 `masked_heatmaps.npy` 中 ROI 外的像素为 `NaN`。
