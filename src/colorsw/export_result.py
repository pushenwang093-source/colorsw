from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from .inspect_fast import hot_colormap, parse_frame_indices
from .logging_utils import friendly_error, logged_run
from .roi import load_tif_roi


def detect_heatmap_file(output_dir: Path, route: str) -> str:
    if route == "fast":
        return "progress_heatmaps.npy"
    if route == "reference":
        return "state_heatmaps.npy"
    if (output_dir / "progress_heatmaps.npy").exists():
        return "progress_heatmaps.npy"
    if (output_dir / "state_heatmaps.npy").exists():
        return "state_heatmaps.npy"
    raise FileNotFoundError(
        "Could not find progress_heatmaps.npy or state_heatmaps.npy in output directory."
    )


def apply_roi_to_heatmaps(heatmaps: np.ndarray, roi_mask: np.ndarray | None) -> np.ndarray:
    masked = np.asarray(heatmaps, dtype=np.float32).copy()
    if roi_mask is not None:
        masked[:, ~roi_mask] = np.nan
    return masked


def save_masked_npy(heatmaps: np.ndarray, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, heatmaps.astype(np.float32), allow_pickle=False)
    return path


def save_png_frames(
    heatmaps: np.ndarray,
    output_dir: Path,
    frame_indices: list[int],
    prefix: str = "frame",
) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for frame_idx in frame_indices:
        frame = np.asarray(heatmaps[frame_idx], dtype=np.float32)
        valid = np.isfinite(frame)
        rgb = hot_colormap(np.nan_to_num(frame, nan=0.0), valid)
        path = output_dir / f"{prefix}_{frame_idx:04d}.png"
        Image.fromarray(rgb, mode="RGB").save(path)
        paths.append(path)
    return paths


def export_result(
    output_dir: str | Path,
    export_dir: str | Path,
    route: str = "auto",
    roi_path: str | Path | None = None,
    save_npy: bool = True,
    save_png: bool = True,
    frames: str | None = None,
    png_all: bool = False,
) -> dict[str, object]:
    output_dir = Path(output_dir)
    export_dir = Path(export_dir)
    export_dir.mkdir(parents=True, exist_ok=True)

    heatmap_file = detect_heatmap_file(output_dir, route)
    heatmaps = np.load(output_dir / heatmap_file, mmap_mode="r")
    frame_count, height, width = heatmaps.shape

    roi_mask = None
    if roi_path:
        roi_mask = load_tif_roi(roi_path, shape=(height, width))

    masked = apply_roi_to_heatmaps(heatmaps, roi_mask)
    written: dict[str, object] = {}

    if save_npy:
        written["masked_npy"] = str(save_masked_npy(masked, export_dir / "masked_heatmaps.npy"))

    if save_png:
        frame_indices = list(range(frame_count)) if png_all else parse_frame_indices(frames, frame_count)
        png_paths = save_png_frames(masked, export_dir / "png_frames", frame_indices)
        written["png_frames"] = [str(path) for path in png_paths]

    metadata = {
        "source_output_dir": str(output_dir),
        "source_heatmap_file": heatmap_file,
        "export_dir": str(export_dir),
        "roi_path": str(roi_path) if roi_path else None,
        "shape": [int(frame_count), int(height), int(width)],
        "save_npy": save_npy,
        "save_png": save_png,
        "png_all": png_all,
        "written": written,
    }
    metadata_path = export_dir / "export_metadata.json"
    with metadata_path.open("w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=2)
    written["metadata"] = str(metadata_path)

    return written


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Export ColorSW fast or reference route results with optional ROI.")
    parser.add_argument("--output", required=True, help="Route output directory.")
    parser.add_argument("--export-dir", required=True, help="Directory to save exported result files.")
    parser.add_argument("--route", choices=["auto", "fast", "reference"], default="auto")
    parser.add_argument("--roi", help="Optional ROI tif. ROI is applied only during export.")
    parser.add_argument("--frames", help="Comma-separated frame indices for PNG export. Defaults to first/middle/last.")
    parser.add_argument("--png-all", action="store_true", help="Export PNG for every frame.")
    parser.add_argument("--no-npy", action="store_true", help="Do not export masked_heatmaps.npy.")
    parser.add_argument("--no-png", action="store_true", help="Do not export PNG frames.")
    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
        with logged_run(args.export_dir, "Export result") as logger:
            written = export_result(
                output_dir=args.output,
                export_dir=args.export_dir,
                route=args.route,
                roi_path=args.roi,
                save_npy=not args.no_npy,
                save_png=not args.no_png,
                frames=args.frames,
                png_all=args.png_all,
            )
            logger.info("Export completed.")
            for key, value in written.items():
                logger.info("%s: %s", key, value)
        return 0
    except Exception as error:
        print(f"Error: {friendly_error(error)}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
