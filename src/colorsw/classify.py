from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np

try:
    from scipy.signal import find_peaks as scipy_find_peaks
except ModuleNotFoundError:
    scipy_find_peaks = None


BoundaryMethod = Literal["auto", "peaks", "quantiles"]


@dataclass(frozen=True)
class ClassifierResult:
    class_map: np.ndarray
    boundaries: np.ndarray
    method: str
    n_classes: int


def find_histogram_peaks(hist: np.ndarray, distance: int, height: int) -> np.ndarray:
    """Find local histogram peaks, using SciPy when available."""
    if scipy_find_peaks is not None:
        peaks, _ = scipy_find_peaks(hist, distance=distance, height=height)
        return peaks

    hist = np.asarray(hist)
    candidates = np.where(
        (hist[1:-1] > hist[:-2])
        & (hist[1:-1] >= hist[2:])
        & (hist[1:-1] >= height)
    )[0] + 1
    if candidates.size == 0:
        return candidates

    ordered = candidates[np.argsort(hist[candidates])[::-1]]
    selected: list[int] = []
    for candidate in ordered:
        if all(abs(int(candidate) - int(existing)) >= distance for existing in selected):
            selected.append(int(candidate))

    return np.asarray(sorted(selected), dtype=np.int64)


def find_luminance_boundaries(
    first_frame_l: np.ndarray,
    n_classes: int = 4,
    method: BoundaryMethod = "auto",
    hist_bins: int = 256,
    peak_distance: int = 5,
    peak_height: int = 100,
) -> tuple[np.ndarray, str]:
    """Find L-channel thresholds for 1 to 5 classes."""
    if not 1 <= n_classes <= 5:
        raise ValueError("n_classes must be between 1 and 5.")
    if n_classes == 1:
        return np.asarray([], dtype=np.float64), "single_class"

    valid_l = np.asarray(first_frame_l)[np.asarray(first_frame_l) > 0]
    if valid_l.size == 0:
        raise ValueError("The first frame contains no valid pixels with L > 0.")

    needed = n_classes - 1
    if method in ("auto", "peaks"):
        hist, bin_edges = np.histogram(first_frame_l, bins=hist_bins, range=(0, 256))
        peaks = find_histogram_peaks(hist, distance=peak_distance, height=peak_height)
        if len(peaks) >= needed:
            peak_heights = hist[peaks]
            top_bins = np.sort(peaks[np.argsort(peak_heights)[-needed:]])
            return bin_edges[top_bins].astype(np.float64), "histogram_peaks"
        if method == "peaks":
            raise ValueError(f"Found {len(peaks)} peaks, but {needed} boundaries are required.")

    percentiles = np.linspace(0, 100, n_classes + 1)[1:-1]
    return np.percentile(valid_l, percentiles).astype(np.float64), "valid_pixel_quantiles"


def make_class_map(first_frame_l: np.ndarray, boundaries: np.ndarray) -> np.ndarray:
    """Create a 1-based class map. Zero means invalid or excluded pixel."""
    first_frame_l = np.asarray(first_frame_l)
    boundaries = np.asarray(boundaries, dtype=np.float64)
    class_map = np.zeros(first_frame_l.shape, dtype=np.uint8)
    valid = first_frame_l > 0

    if boundaries.size == 0:
        class_map[valid] = 1
        return class_map

    class_map[valid] = np.searchsorted(boundaries, first_frame_l[valid], side="left") + 1
    return class_map


def classify_by_first_frame_luminance(
    lab_frames: np.ndarray,
    n_classes: int = 4,
    method: BoundaryMethod = "auto",
) -> ClassifierResult:
    first_frame_l = np.asarray(lab_frames[0, :, :, 0])
    boundaries, used_method = find_luminance_boundaries(first_frame_l, n_classes, method)
    return ClassifierResult(
        class_map=make_class_map(first_frame_l, boundaries),
        boundaries=boundaries,
        method=used_method,
        n_classes=n_classes,
    )
