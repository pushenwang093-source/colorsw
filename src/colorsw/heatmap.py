from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import numpy as np

try:
    import cv2
except ModuleNotFoundError:
    cv2 = None

from .roi import full_roi


DEFAULT_COLORMAP = cv2.COLORMAP_HOT if cv2 is not None else 2


def mapped_results_to_heatmaps(mapped_results: Iterable[dict[str, object]], shape: tuple[int, int]) -> np.ndarray:
    """Convert mapped pixel progress records to (T, H, W) heatmaps."""
    mapped_results = list(mapped_results)
    if not mapped_results:
        raise ValueError("No mapped results were provided.")

    height, width = shape
    frame_count = len(mapped_results[0]["mapped_time_parameters"])
    heatmaps = np.full((frame_count, height, width), np.nan, dtype=np.float32)

    for item in mapped_results:
        x, y = item["position"]
        heatmaps[:, int(y), int(x)] = np.asarray(item["mapped_time_parameters"], dtype=np.float32)

    return heatmaps


def render_heatmap_video(
    heatmaps: np.ndarray,
    output_path: str | Path,
    roi_mask: np.ndarray | None = None,
    fps: int = 10,
    colormap: int = DEFAULT_COLORMAP,
) -> Path:
    """Render progress heatmaps to a video, applying ROI only at export time."""
    if cv2 is None:
        raise RuntimeError("OpenCV is required to render heatmap videos.")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    frame_count, height, width = heatmaps.shape
    if roi_mask is None:
        roi_mask = full_roi((height, width))

    writer = cv2.VideoWriter(
        str(output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )

    try:
        for frame_idx in range(frame_count):
            frame = np.asarray(heatmaps[frame_idx], dtype=np.float32)
            valid = np.isfinite(frame) & roi_mask

            normalized = np.zeros((height, width), dtype=np.uint8)
            normalized[valid] = np.clip(frame[valid] * 255.0, 0, 255).astype(np.uint8)

            colored = cv2.applyColorMap(normalized, colormap)
            colored[~valid] = 0
            writer.write(colored)
    finally:
        writer.release()

    return output_path
