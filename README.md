# ColorSW

ColorSW is a Python-based tool for estimating reaction progress from video color changes. It supports a fast uniform-progress route and a slower reference/Viterbi route for non-uniform progress, including variable speed, pauses, termination, and backward motion.

The project currently provides both command-line tools and a simple PySide6 desktop GUI.

## Main Features

- Fast route for approximately uniform, monotonic reaction progress.
- Reference/Viterbi route for non-uniform reaction progress.
- Input from Lab `.npy` arrays or video files such as `.mp4`.
- Configurable luminance class count from 1 to 5.
- ROI creation from automatic subject detection, manual thresholding, class selection, or imported black-white tif masks.
- Export and inspection tools for heatmaps, ROI-masked results, PNG frames, and point progress curves.
- Optional preservation of large intermediate files.
- PyInstaller packaging scripts for CLI and GUI builds.

## Project Layout

```text
src/colorsw/        Core package and GUI source code
configs/            Example configuration files
docs/               User and developer documentation
*.py                Convenience launchers
*.ps1               Windows build scripts
requirements*.txt   Dependency lists
```

Generated outputs, packaged applications, caches, and large data files are intentionally excluded from git.

## Quick CLI Examples

Run the fast route from an existing Lab `.npy` file:

```powershell
python E:\colorsw\colorsw.py fast --input E:\colorsw\data\sample\0.25c_dis_fin_nofixed_small.npy --output E:\colorsw\outputs\demo_fast --classes 4 --no-video
```

Run the fast route from an `.mp4` video:

```powershell
python E:\colorsw\colorsw.py fast --input E:\your_video.mp4 --output E:\colorsw\outputs\video_fast --frames 200 --classes 4 --no-save-intermediates --no-video
```

Run a small reference-route smoke test:

```powershell
python E:\colorsw\colorsw.py reference --config E:\colorsw\configs\reference_route.example.json
```

Create an ROI from classes:

```powershell
python E:\colorsw\colorsw.py roi class --class-map E:\colorsw\outputs\demo_fast\class_map.npy --classes 2,3 --output E:\colorsw\outputs\roi_class_2_3.tif
```

Export ROI-masked results:

```powershell
python E:\colorsw\colorsw.py export --output E:\colorsw\outputs\demo_fast --export-dir E:\colorsw\outputs\export_fast_roi --roi E:\colorsw\outputs\roi_class_2_3.tif
```

## GUI

Install UI dependencies:

```powershell
python -m pip install -r E:\colorsw\requirements-ui.txt
```

Run the GUI:

```powershell
python E:\colorsw\gui.py
```

## Packaging

Build the command-line application:

```powershell
powershell -ExecutionPolicy Bypass -File E:\colorsw\build_windows.ps1 -Python "C:\Users\mmadoka\AppData\Local\Programs\Python\Python313\python.exe"
```

Build the GUI application:

```powershell
powershell -ExecutionPolicy Bypass -File E:\colorsw\build_gui_windows.ps1 -Python "C:\Users\mmadoka\AppData\Local\Programs\Python\Python313\python.exe"
```

Packaged outputs are generated under `dist/`, which is not tracked by git.

## Documentation

See the `docs/` folder for route design, dependencies, ROI usage, export usage, packaging notes, GUI notes, and changelog.

## License

No open-source license has been selected yet. Unless a license is added, all rights are reserved by default.

