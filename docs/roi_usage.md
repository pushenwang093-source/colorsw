# ROI 使用说明

ROI 在 ColorSW 中用于结果导出和结果查看阶段，不提前删除中间计算数据。这样更换 ROI 时通常不需要重新跑完整分析。

## 四种 ROI 来源

第一种是自动主体 ROI，对应原 `6-9-3 ROI_subject.py` 的方向。它根据 Lab 数据的动态黑背景和首帧亮度自动生成 ROI，并保存为 tif。

```powershell
python E:\colorsw\make_roi.py auto-subject --input E:\colorsw\data\sample\0.25c_dis_fin_nofixed_small.npy --output E:\colorsw\outputs\roi_auto_subject.tif
```

第二种是阈值手动 ROI，对应原 `6-9 ROI_selection.py` 的核心逻辑。当前阶段先用命令行参数代替交互滑条，后续可以接入真正的界面。

```powershell
python E:\colorsw\make_roi.py manual-threshold --input E:\colorsw\data\sample\0.25c_dis_fin_nofixed_small.npy --output E:\colorsw\outputs\roi_manual.tif --threshold 127 --dilate-radius 1 --erode-radius 0
```

第三种是根据 class 选择 ROI。它从快速路线生成的 `class_map.npy` 中选择一个或多个 class。

```powershell
python E:\colorsw\make_roi.py class --class-map E:\colorsw\outputs\demo_fast\class_map.npy --classes 2,3 --output E:\colorsw\outputs\roi_class_2_3.tif
```

第四种是导入已有黑白 tif。软件会把它标准化为内部使用的黑白 ROI tif。

```powershell
python E:\colorsw\make_roi.py import-tif --input E:\colorsw\outputs\roi_class_2_3.tif --output E:\colorsw\outputs\roi_imported_standardized.tif
```

前三种方法不依赖用户上传 tif，都会保存新的 ROI tif 和同名 JSON 元数据。导入 tif 方法也会保存一个标准化副本，方便后续结果导出统一处理。
