from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import numpy as np

from .export_result import export_result
from .fast_route import run_fast_route_from_lab_npy
from .make_roi import main as make_roi_main
from .reference_route import run_reference_route_from_lab_npy


def require_file(path: Path) -> None:
    if not path.exists():
        raise AssertionError(f"Expected file was not created: {path}")


def run_self_test(root: str | Path, keep_outputs: bool = False) -> Path:
    root = Path(root)
    sample = root / "data" / "sample" / "0.25c_dis_fin_nofixed_small.npy"
    if not sample.exists():
        raise FileNotFoundError(f"Sample data not found: {sample}")

    test_dir = root / "outputs" / "self_test"
    if test_dir.exists() and not keep_outputs:
        shutil.rmtree(test_dir)
    test_dir.mkdir(parents=True, exist_ok=True)

    fast_dir = test_dir / "fast"
    fast_outputs = run_fast_route_from_lab_npy(
        lab_npy_path=sample,
        output_dir=fast_dir,
        n_classes=4,
        render_video=False,
        batch_size=20000,
    )
    for path in fast_outputs.values():
        require_file(Path(path))

    heatmaps = np.load(fast_dir / "progress_heatmaps.npy", mmap_mode="r")
    if heatmaps.shape != (20, 840, 1120):
        raise AssertionError(f"Unexpected fast heatmap shape: {heatmaps.shape}")

    roi_path = test_dir / "roi_class_2_3.tif"
    make_roi_main(
        [
            "class",
            "--class-map",
            str(fast_dir / "class_map.npy"),
            "--classes",
            "2,3",
            "--output",
            str(roi_path),
        ]
    )
    require_file(roi_path)

    export_dir = test_dir / "export_fast"
    export_result(
        output_dir=fast_dir,
        export_dir=export_dir,
        route="fast",
        roi_path=roi_path,
        save_npy=True,
        save_png=True,
        frames="0,19",
    )
    require_file(export_dir / "masked_heatmaps.npy")
    require_file(export_dir / "png_frames" / "frame_0000.png")
    require_file(export_dir / "png_frames" / "frame_0019.png")

    reference_dir = test_dir / "reference_smoke"
    reference_outputs = run_reference_route_from_lab_npy(
        reference_npy_path=sample,
        target_npy_path=sample,
        output_dir=reference_dir,
        n_classes=4,
        pixel_batch_size=500,
        max_pixels_per_class=200,
        render_video=False,
    )
    for path in reference_outputs.values():
        require_file(Path(path))

    state_heatmaps = np.load(reference_dir / "state_heatmaps.npy", mmap_mode="r")
    if state_heatmaps.shape != (20, 840, 1120):
        raise AssertionError(f"Unexpected reference heatmap shape: {state_heatmaps.shape}")

    return test_dir


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run ColorSW minimal self-test.")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[2]), help="ColorSW project root.")
    parser.add_argument("--keep-outputs", action="store_true", help="Keep previous self-test outputs.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    test_dir = run_self_test(args.root, keep_outputs=args.keep_outputs)
    print("ColorSW self-test passed.")
    print(test_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

