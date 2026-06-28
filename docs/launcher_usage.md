# 统一启动入口

ColorSW 现在保留原来的单独入口，例如 `run_fast.py`、`run_reference.py`、`make_roi.py`、`inspect_fast.py` 和 `export_result.py`。同时新增统一入口 `colorsw.py`，后续打包时优先打包这个入口。

## 查看帮助

```powershell
python E:\colorsw\colorsw.py --help
```

## 快速匀速路线

```powershell
python E:\colorsw\colorsw.py fast --config E:\colorsw\configs\fast_route.example.json
```

等价于运行 `run_fast.py`。

快速路线也支持直接输入视频：

```powershell
python E:\colorsw\colorsw.py fast --input E:\your_video.mp4 --output E:\colorsw\outputs\video_fast --frames 200 --classes 4 --no-video
```

如果不想保留大型中间文件，可以加入：

```powershell
--no-save-intermediates
```

## 通用非匀速路线

```powershell
python E:\colorsw\colorsw.py reference --config E:\colorsw\configs\reference_route.example.json
```

也可以写成：

```powershell
python E:\colorsw\colorsw.py slow --config E:\colorsw\configs\reference_route.example.json
```

慢速路线也支持视频输入：

```powershell
python E:\colorsw\colorsw.py reference --reference E:\reference_video.mp4 --target E:\target_video.mp4 --output E:\colorsw\outputs\reference_video --reference-frames 200 --target-frames 200
```

## ROI

```powershell
python E:\colorsw\colorsw.py roi class --class-map E:\colorsw\outputs\demo_fast\class_map.npy --classes 2,3 --output E:\colorsw\outputs\roi_class_2_3.tif
```

## 检查图导出

```powershell
python E:\colorsw\colorsw.py inspect --output E:\colorsw\outputs\demo_fast
```

## 结果导出

```powershell
python E:\colorsw\colorsw.py export --output E:\colorsw\outputs\demo_fast --export-dir E:\colorsw\outputs\export_fast_roi --roi E:\colorsw\outputs\roi_class_2_3.tif
```

## 打包意义

统一入口的作用是让未来打包程序时只需要面对一个主程序。普通用户最终可以只看到一个 `ColorSW.exe`，内部再通过子命令或界面调用 fast、reference、roi、inspect 和 export。
