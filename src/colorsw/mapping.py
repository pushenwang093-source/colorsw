from __future__ import annotations

from collections.abc import Sequence

import numpy as np


def map_local_to_global_progress(
    global_delta_by_class: Sequence[dict[str, object]],
    local_delta_by_class: dict[int, Sequence[dict[str, object]]],
    batch_size: int = 10000,
) -> dict[int, list[dict[str, object]]]:
    """Map each pixel cumulative delta curve onto its class global progress curve."""
    output: dict[int, list[dict[str, object]]] = {}
    global_lookup = {int(item["class"]): item for item in global_delta_by_class}

    for class_idx, local_tracks in local_delta_by_class.items():
        global_item = global_lookup[class_idx]
        global_cumulative = np.asarray(global_item["cumulative_delta_e"], dtype=np.float32)
        global_time = np.asarray(global_item["time"], dtype=np.float32)

        mapped_tracks = []
        for start in range(0, len(local_tracks), batch_size):
            batch = local_tracks[start : start + batch_size]
            local_curves = np.asarray([track["cumulative_delta_e"] for track in batch], dtype=np.float32)
            diff = np.abs(local_curves[:, :, None] - global_cumulative[None, None, :])
            closest = np.argmin(diff, axis=2)
            mapped_times = global_time[closest]

            for track, mapped_time in zip(batch, mapped_times):
                mapped_tracks.append(
                    {
                        "position": track["position"],
                        "class": class_idx,
                        "mapped_time_parameters": mapped_time.astype(np.float32),
                        "original_time_parameters": np.asarray(track["time"], dtype=np.float32),
                    }
                )

        output[class_idx] = mapped_tracks

    return output
