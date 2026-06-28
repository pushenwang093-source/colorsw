from __future__ import annotations

from collections.abc import Sequence

import numpy as np


DEFAULT_WEIGHTS = np.asarray([2.0, 1.0, 1.0], dtype=np.float32)


def default_time_values(frame_count: int) -> np.ndarray:
    return np.linspace(0.01, 1.00, frame_count, dtype=np.float32)


def relative_delta_e(lab1: np.ndarray, lab2: np.ndarray, weights: np.ndarray = DEFAULT_WEIGHTS) -> np.ndarray:
    """Relative weighted Lab distance used by the original fast route."""
    lab1 = np.asarray(lab1, dtype=np.float32)
    lab2 = np.asarray(lab2, dtype=np.float32)
    safe_lab1 = np.where(lab1 == 0, 1e-6, lab1)
    return np.sqrt(np.sum(((lab2 - lab1) ** 2) / (weights * safe_lab1**2), axis=-1))


def class_mean_tracks(
    lab_frames: np.ndarray,
    class_map: np.ndarray,
    n_classes: int,
    time_values: np.ndarray | None = None,
) -> list[dict[str, object]]:
    """Calculate mean Lab trajectory for every class."""
    frame_count = lab_frames.shape[0]
    if time_values is None:
        time_values = default_time_values(frame_count)

    results = []
    for class_idx in range(1, n_classes + 1):
        mask = class_map == class_idx
        pixel_count = int(np.count_nonzero(mask))
        means = np.zeros((frame_count, 3), dtype=np.float32)

        if pixel_count:
            for frame_idx in range(frame_count):
                means[frame_idx] = np.mean(lab_frames[frame_idx][mask], axis=0)

        results.append(
            {
                "class": class_idx,
                "pixel_count": pixel_count,
                "mean_lab": means,
                "time": np.asarray(time_values, dtype=np.float32),
            }
        )

    return results


def global_delta_by_class(class_means: Sequence[dict[str, object]]) -> list[dict[str, object]]:
    """Calculate per-frame and cumulative delta E for every class mean track."""
    results = []
    for item in class_means:
        mean_lab = np.asarray(item["mean_lab"], dtype=np.float32)
        time_values = np.asarray(item["time"], dtype=np.float32)
        delta_e = relative_delta_e(mean_lab[0], mean_lab).astype(np.float32)
        cumulative = np.cumsum(delta_e).astype(np.float32)
        results.append(
            {
                "class": int(item["class"]),
                "pixel_count": int(item.get("pixel_count", 0)),
                "delta_e": delta_e,
                "cumulative_delta_e": cumulative,
                "time": time_values,
            }
        )
    return results


def build_pixel_tracks(
    lab_frames: np.ndarray,
    class_map: np.ndarray,
    time_values: np.ndarray | None = None,
    skip_constant: bool = True,
) -> list[dict[str, object]]:
    """Build per-pixel Lab tracks for valid classified pixels."""
    frame_count, height, width, _ = lab_frames.shape
    if time_values is None:
        time_values = default_time_values(frame_count)

    tracks = []
    for y in range(height):
        for x in range(width):
            class_idx = int(class_map[y, x])
            if class_idx == 0:
                continue

            color_change = np.asarray(lab_frames[:, y, x, :], dtype=np.float32)
            if skip_constant and np.all(np.std(color_change, axis=0) < 1e-6):
                continue

            tracks.append(
                {
                    "position": (x, y),
                    "class": class_idx,
                    "color_change": color_change,
                    "time": np.asarray(time_values, dtype=np.float32),
                }
            )

    return tracks


def pixel_cumulative_delta_by_class(
    pixel_tracks: Sequence[dict[str, object]],
    n_classes: int,
    batch_size: int = 10000,
) -> dict[int, list[dict[str, object]]]:
    """Calculate cumulative delta E for pixel tracks using CPU batches."""
    by_class: dict[int, list[dict[str, object]]] = {i: [] for i in range(1, n_classes + 1)}
    for track in pixel_tracks:
        by_class[int(track["class"])].append(track)

    output: dict[int, list[dict[str, object]]] = {i: [] for i in range(1, n_classes + 1)}
    for class_idx, tracks in by_class.items():
        for start in range(0, len(tracks), batch_size):
            batch = tracks[start : start + batch_size]
            color_changes = np.asarray([t["color_change"] for t in batch], dtype=np.float32)
            initial = color_changes[:, 0, :]
            delta_e = relative_delta_e(initial[:, None, :], color_changes)
            cumulative = np.cumsum(delta_e, axis=1).astype(np.float32)

            for track, cumulative_delta_e in zip(batch, cumulative):
                output[class_idx].append(
                    {
                        "position": track["position"],
                        "class": class_idx,
                        "cumulative_delta_e": cumulative_delta_e,
                        "time": track["time"],
                    }
                )

    return output


def pixel_cumulative_delta_from_frames_by_class(
    lab_frames: np.ndarray,
    class_map: np.ndarray,
    n_classes: int,
    time_values: np.ndarray | None = None,
    batch_size: int = 10000,
    skip_constant: bool = True,
) -> dict[int, list[dict[str, object]]]:
    """Calculate per-pixel cumulative delta E directly from frames.

    This avoids building a huge intermediate Python list of full color tracks.
    """
    frame_count = lab_frames.shape[0]
    if time_values is None:
        time_values = default_time_values(frame_count)

    output: dict[int, list[dict[str, object]]] = {i: [] for i in range(1, n_classes + 1)}
    for class_idx in range(1, n_classes + 1):
        positions_yx = np.argwhere(class_map == class_idx)
        for start in range(0, len(positions_yx), batch_size):
            batch_positions = positions_yx[start : start + batch_size]
            if batch_positions.size == 0:
                continue

            y = batch_positions[:, 0]
            x = batch_positions[:, 1]
            color_changes = np.asarray(lab_frames[:, y, x, :], dtype=np.float32).transpose(1, 0, 2)

            if skip_constant:
                keep = np.any(np.std(color_changes, axis=1) >= 1e-6, axis=1)
                color_changes = color_changes[keep]
                batch_positions = batch_positions[keep]
                if color_changes.size == 0:
                    continue

            initial = color_changes[:, 0, :]
            delta_e = relative_delta_e(initial[:, None, :], color_changes)
            cumulative = np.cumsum(delta_e, axis=1).astype(np.float32)

            for position_yx, cumulative_delta_e in zip(batch_positions, cumulative):
                output[class_idx].append(
                    {
                        "position": (int(position_yx[1]), int(position_yx[0])),
                        "class": class_idx,
                        "cumulative_delta_e": cumulative_delta_e,
                        "time": np.asarray(time_values, dtype=np.float32),
                    }
                )

    return output
