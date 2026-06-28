from __future__ import annotations

from pathlib import Path

import numpy as np

from .classify import classify_by_first_frame_luminance
from .color_delta import (
    class_mean_tracks,
    global_delta_by_class,
    pixel_cumulative_delta_from_frames_by_class,
)
from .heatmap import mapped_results_to_heatmaps, render_heatmap_video
from .io import load_lab_frames, save_npy
from .mapping import map_local_to_global_progress


def run_fast_route_from_lab_npy(
    lab_npy_path: str | Path,
    output_dir: str | Path,
    n_classes: int = 4,
    render_video: bool = True,
    batch_size: int = 10000,
    save_intermediates: bool = True,
) -> dict[str, Path]:
    """Run the fast uniform-progress route from an existing Lab NPY file."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    lab_frames = load_lab_frames(lab_npy_path, mmap_mode="r")
    classifier = classify_by_first_frame_luminance(lab_frames, n_classes=n_classes)

    class_means = class_mean_tracks(lab_frames, classifier.class_map, n_classes)
    global_delta = global_delta_by_class(class_means)
    local_delta = pixel_cumulative_delta_from_frames_by_class(
        lab_frames,
        classifier.class_map,
        n_classes,
        batch_size=batch_size,
    )
    mapped_by_class = map_local_to_global_progress(global_delta, local_delta, batch_size=batch_size)
    mapped_all = [item for class_items in mapped_by_class.values() for item in class_items]
    heatmaps = mapped_results_to_heatmaps(mapped_all, lab_frames.shape[1:3])

    outputs = {
        "class_map": save_npy(output_dir / "class_map.npy", classifier.class_map, allow_pickle=False),
        "global_delta": save_npy(output_dir / "global_delta_by_class.npy", global_delta),
        "heatmaps": save_npy(output_dir / "progress_heatmaps.npy", heatmaps, allow_pickle=False),
    }

    if save_intermediates:
        outputs.update(
            {
                "class_means": save_npy(output_dir / "class_means.npy", class_means),
                "local_delta": save_npy(output_dir / "local_delta_by_class.npy", local_delta),
                "mapped": save_npy(output_dir / "mapped_by_class.npy", mapped_by_class),
            }
        )

    np.savez(
        output_dir / "classification_settings.npz",
        boundaries=classifier.boundaries,
        n_classes=np.asarray([classifier.n_classes], dtype=np.int32),
        method=np.asarray([classifier.method]),
        save_intermediates=np.asarray([save_intermediates], dtype=bool),
    )

    if render_video:
        try:
            outputs["heatmap_video"] = render_heatmap_video(
                heatmaps,
                output_dir / "progress_heatmap.mp4",
            )
        except RuntimeError as error:
            print(f"Skipping heatmap video: {error}")

    return outputs
