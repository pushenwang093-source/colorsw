from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .classify import classify_by_first_frame_luminance, make_class_map
from .heatmap import render_heatmap_video
from .io import load_lab_frames, save_npy


def regularize_covariance(covariance: np.ndarray, shrinkage: float = 0.05) -> np.ndarray:
    covariance = np.asarray(covariance, dtype=np.float64)
    covariance = 0.5 * (covariance + covariance.T)
    diagonal = np.diag(np.diag(covariance))
    regularized = (1.0 - shrinkage) * covariance + shrinkage * diagonal
    scale = max(float(np.trace(regularized) / 3.0), 1e-6)
    regularized += np.eye(3, dtype=np.float64) * max(scale * 1e-4, 1e-6)
    return regularized


def describe_lab_cloud(lab_pixels: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    lab_pixels = np.asarray(lab_pixels, dtype=np.float64)
    if lab_pixels.shape[0] < 2:
        mean = np.mean(lab_pixels, axis=0) if lab_pixels.size else np.zeros(3, dtype=np.float64)
        return mean, np.eye(3, dtype=np.float64)
    mean = np.mean(lab_pixels, axis=0)
    covariance = regularize_covariance(np.cov(lab_pixels, rowvar=False, ddof=1))
    inverse_covariance = np.linalg.pinv(covariance, hermitian=True)
    return mean, inverse_covariance


def build_reference_tube(
    reference_frames: np.ndarray,
    n_classes: int = 4,
) -> dict[str, object]:
    classifier = classify_by_first_frame_luminance(reference_frames, n_classes=n_classes)
    class_map = classifier.class_map
    frame_count = reference_frames.shape[0]
    state_parameter = np.linspace(0.01, 1.00, frame_count, dtype=np.float32)
    classes = []

    for class_idx in range(1, n_classes + 1):
        mask = class_map == class_idx
        pixel_count = int(np.count_nonzero(mask))
        if pixel_count == 0:
            classes.append(
                {
                    "class": class_idx,
                    "pixel_count": 0,
                    "state_parameter": state_parameter,
                    "mean_lab": np.zeros((frame_count, 3), dtype=np.float32),
                    "inverse_covariance": np.repeat(np.eye(3)[None, :, :], frame_count, axis=0).astype(np.float32),
                    "initial_mean_lab": np.zeros(3, dtype=np.float32),
                }
            )
            continue

        initial_pixels = np.asarray(reference_frames[0][mask], dtype=np.float64)
        initial_mean = np.mean(initial_pixels, axis=0)
        mean_lab = np.zeros((frame_count, 3), dtype=np.float32)
        inverse_covariance = np.zeros((frame_count, 3, 3), dtype=np.float32)

        for frame_idx in range(frame_count):
            current_pixels = np.asarray(reference_frames[frame_idx][mask], dtype=np.float64)
            aligned_pixels = current_pixels - initial_pixels + initial_mean
            mean, inv_cov = describe_lab_cloud(aligned_pixels)
            mean_lab[frame_idx] = mean.astype(np.float32)
            inverse_covariance[frame_idx] = inv_cov.astype(np.float32)

        classes.append(
            {
                "class": class_idx,
                "pixel_count": pixel_count,
                "state_parameter": state_parameter,
                "mean_lab": mean_lab,
                "inverse_covariance": inverse_covariance,
                "initial_mean_lab": initial_mean.astype(np.float32),
            }
        )

    return {
        "n_classes": n_classes,
        "state_parameter": state_parameter,
        "class_boundaries_l": classifier.boundaries,
        "class_boundary_method": classifier.method,
        "class_map": class_map,
        "classes": classes,
    }


def squared_mahalanobis(
    corrected_pixels: np.ndarray,
    reference_mean_lab: np.ndarray,
    reference_inverse_covariance: np.ndarray,
) -> np.ndarray:
    differences = corrected_pixels[:, :, None, :] - reference_mean_lab[None, None, :, :]
    costs = np.einsum(
        "ntsi,sij,ntsj->nts",
        differences,
        reference_inverse_covariance,
        differences,
        optimize=True,
    )
    return np.maximum(costs, 0.0).astype(np.float32)


def viterbi_paths_cpu(
    costs: np.ndarray,
    max_state_jump: int = 4,
    transition_weight: float = 1.0,
    use_initial_prior: bool = True,
    initial_prior_weight: float = 0.25,
) -> tuple[np.ndarray, np.ndarray]:
    pixel_count, frame_count, state_count = costs.shape
    deltas = np.arange(-max_state_jump, max_state_jump + 1, dtype=np.int16)
    previous_cost = costs[:, 0, :].astype(np.float32, copy=True)

    if use_initial_prior:
        initial_best = np.argmin(previous_cost, axis=1)
        state_indices = np.arange(state_count, dtype=np.float32)[None, :]
        previous_cost += initial_prior_weight * (state_indices - initial_best[:, None].astype(np.float32)) ** 2

    back_delta = np.zeros((frame_count, pixel_count, state_count), dtype=np.int16)

    for frame_idx in range(1, frame_count):
        candidate_stack = np.full((len(deltas), pixel_count, state_count), np.inf, dtype=np.float32)
        for delta_idx, delta in enumerate(deltas):
            penalty = transition_weight * float(delta) ** 2
            if delta == 0:
                candidate_stack[delta_idx] = previous_cost + penalty
            elif delta > 0:
                candidate_stack[delta_idx, :, : state_count - delta] = previous_cost[:, delta:] + penalty
            else:
                step = -int(delta)
                candidate_stack[delta_idx, :, step:] = previous_cost[:, : state_count - step] + penalty

        best_delta_indices = np.argmin(candidate_stack, axis=0)
        best_previous = np.take_along_axis(candidate_stack, best_delta_indices[None, :, :], axis=0)[0]
        previous_cost = costs[:, frame_idx, :] + best_previous
        back_delta[frame_idx] = deltas[best_delta_indices]

    state_paths = np.zeros((pixel_count, frame_count), dtype=np.int16)
    state_paths[:, -1] = np.argmin(previous_cost, axis=1).astype(np.int16)
    pixel_indices = np.arange(pixel_count)

    for frame_idx in range(frame_count - 1, 0, -1):
        current = state_paths[:, frame_idx]
        state_paths[:, frame_idx - 1] = current + back_delta[frame_idx, pixel_indices, current]

    selected_cost = np.zeros((pixel_count, frame_count), dtype=np.float32)
    for frame_idx in range(frame_count):
        selected_cost[:, frame_idx] = costs[pixel_indices, frame_idx, state_paths[:, frame_idx]]

    return state_paths, selected_cost


def create_target_class_map(target_frames: np.ndarray, reference_tube: dict[str, object]) -> np.ndarray:
    boundaries = np.asarray(reference_tube["class_boundaries_l"], dtype=np.float64)
    return make_class_map(target_frames[0, :, :, 0], boundaries)


def run_reference_route_from_lab_npy(
    reference_npy_path: str | Path,
    target_npy_path: str | Path,
    output_dir: str | Path,
    n_classes: int = 4,
    pixel_batch_size: int = 2000,
    max_pixels_per_class: int | None = None,
    max_state_jump: int = 4,
    transition_weight: float = 1.0,
    render_video: bool = False,
    save_intermediates: bool = True,
) -> dict[str, Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    reference_frames = load_lab_frames(reference_npy_path, mmap_mode="r")
    target_frames = load_lab_frames(target_npy_path, mmap_mode="r")
    if reference_frames.shape[1:] != target_frames.shape[1:]:
        raise ValueError(f"Reference and target spatial shapes differ: {reference_frames.shape} vs {target_frames.shape}.")

    reference_tube = build_reference_tube(reference_frames, n_classes=n_classes)
    target_class_map = create_target_class_map(target_frames, reference_tube)
    frame_count, height, width, _ = target_frames.shape
    heatmaps = np.full((frame_count, height, width), np.nan, dtype=np.float32)
    path_dir = output_dir / "path_shards"
    if save_intermediates:
        path_dir.mkdir(parents=True, exist_ok=True)

    reference_classes = {int(item["class"]): item for item in reference_tube["classes"]}
    class_counts: dict[str, int] = {}

    for class_idx in range(1, n_classes + 1):
        positions_yx = np.argwhere(target_class_map == class_idx)
        if max_pixels_per_class is not None:
            positions_yx = positions_yx[:max_pixels_per_class]
        class_counts[str(class_idx)] = int(len(positions_yx))
        if len(positions_yx) == 0:
            continue

        ref_class = reference_classes[class_idx]
        reference_mean_lab = np.asarray(ref_class["mean_lab"], dtype=np.float32)
        reference_inverse_covariance = np.asarray(ref_class["inverse_covariance"], dtype=np.float32)
        reference_initial_mean = np.asarray(ref_class["initial_mean_lab"], dtype=np.float32)
        state_parameter = np.asarray(ref_class["state_parameter"], dtype=np.float32)

        for shard_idx, start in enumerate(range(0, len(positions_yx), pixel_batch_size)):
            batch_positions = positions_yx[start : start + pixel_batch_size]
            y = batch_positions[:, 0]
            x = batch_positions[:, 1]
            initial_pixels = np.asarray(target_frames[0, y, x, :], dtype=np.float32)
            target_pixels = np.asarray(target_frames[:, y, x, :], dtype=np.float32).transpose(1, 0, 2)
            corrected = target_pixels - initial_pixels[:, None, :] + reference_initial_mean[None, None, :]

            costs = squared_mahalanobis(corrected, reference_mean_lab, reference_inverse_covariance)
            state_indices, selected_cost = viterbi_paths_cpu(
                costs,
                max_state_jump=max_state_jump,
                transition_weight=transition_weight,
            )
            mapped_state = state_parameter[state_indices]
            heatmaps[:, y, x] = mapped_state.T

            if save_intermediates:
                np.savez_compressed(
                    path_dir / f"class_{class_idx}_path_shard_{shard_idx:04d}.npz",
                    positions_xy=batch_positions[:, ::-1].astype(np.int32),
                    state_indices=state_indices.astype(np.int16),
                    mapped_state=mapped_state.astype(np.float32),
                    selected_cost=selected_cost.astype(np.float32),
                )

    outputs = {
        "target_class_map": save_npy(output_dir / "target_class_map.npy", target_class_map, allow_pickle=False),
        "state_heatmaps": save_npy(output_dir / "state_heatmaps.npy", heatmaps, allow_pickle=False),
    }

    if save_intermediates:
        outputs["reference_tube"] = save_npy(output_dir / "reference_tube.npy", reference_tube)

    metadata = {
        "route": "reference_viterbi_cpu",
        "reference_npy_path": str(reference_npy_path),
        "target_npy_path": str(target_npy_path),
        "n_classes": n_classes,
        "pixel_batch_size": pixel_batch_size,
        "max_pixels_per_class": max_pixels_per_class,
        "max_state_jump": max_state_jump,
        "transition_weight": transition_weight,
        "save_intermediates": save_intermediates,
        "class_pixel_counts_processed": class_counts,
        "shape": list(target_frames.shape),
    }
    with (output_dir / "reference_route_settings.json").open("w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=2)

    if render_video:
        try:
            outputs["heatmap_video"] = render_heatmap_video(heatmaps, output_dir / "state_heatmap.mp4")
        except RuntimeError as error:
            print(f"Skipping heatmap video: {error}")

    return outputs
