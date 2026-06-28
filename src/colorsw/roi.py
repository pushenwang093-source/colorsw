from __future__ import annotations

from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

try:
    import cv2
except ModuleNotFoundError:
    cv2 = None


def load_tif_roi(path: str | Path, shape: tuple[int, int] | None = None) -> np.ndarray:
    """Load a black-white ROI image. True means keep the pixel."""
    image = Image.open(path).convert("L")
    mask = np.asarray(image) > 127
    if shape is not None and mask.shape != shape:
        mask = resize_mask(mask, shape)
    return mask


def save_tif_roi(mask: np.ndarray, path: str | Path) -> Path:
    """Save a boolean ROI mask as an 8-bit black-white tif."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image = (np.asarray(mask, dtype=bool).astype(np.uint8) * 255)
    Image.fromarray(image, mode="L").save(output_path)
    return output_path


def resize_mask(mask: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    height, width = shape
    image = Image.fromarray(np.asarray(mask, dtype=np.uint8) * 255, mode="L")
    resized = image.resize((width, height), Image.Resampling.NEAREST)
    return np.asarray(resized) > 127


def roi_from_class_map(class_map: np.ndarray, classes: list[int] | tuple[int, ...]) -> np.ndarray:
    """Create an ROI mask from selected class ids."""
    return np.isin(class_map, np.asarray(classes, dtype=class_map.dtype))


def full_roi(shape: tuple[int, int]) -> np.ndarray:
    return np.ones(shape, dtype=bool)


def apply_roi_to_frame(frame: np.ndarray, roi_mask: np.ndarray, fill_value: float = np.nan) -> np.ndarray:
    """Apply ROI at export/view time without changing intermediate results."""
    output = np.array(frame, copy=True)
    output[~roi_mask] = fill_value
    return output


def normalize_to_uint8(image: np.ndarray) -> np.ndarray:
    image = np.asarray(image, dtype=np.float32)
    finite = np.isfinite(image)
    if not finite.any():
        return np.zeros(image.shape, dtype=np.uint8)
    min_value = float(np.min(image[finite]))
    max_value = float(np.max(image[finite]))
    if max_value <= min_value:
        return np.zeros(image.shape, dtype=np.uint8)
    scaled = (image - min_value) / (max_value - min_value)
    return np.clip(scaled * 255.0, 0, 255).astype(np.uint8)


def otsu_threshold(values: np.ndarray) -> int:
    values = np.asarray(values, dtype=np.uint8).ravel()
    if values.size == 0:
        return 0
    hist = np.bincount(values, minlength=256).astype(np.float64)
    total = values.size
    sum_total = np.dot(np.arange(256), hist)
    weight_background = 0.0
    sum_background = 0.0
    best_threshold = 0
    best_variance = -1.0

    for threshold in range(256):
        weight_background += hist[threshold]
        if weight_background == 0:
            continue
        weight_foreground = total - weight_background
        if weight_foreground == 0:
            break
        sum_background += threshold * hist[threshold]
        mean_background = sum_background / weight_background
        mean_foreground = (sum_total - sum_background) / weight_foreground
        variance = weight_background * weight_foreground * (mean_background - mean_foreground) ** 2
        if variance > best_variance:
            best_variance = variance
            best_threshold = threshold

    return best_threshold


def ellipse_offsets(radius: int) -> list[tuple[int, int]]:
    if radius <= 0:
        return [(0, 0)]
    offsets = []
    r2 = radius * radius
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx * dx + dy * dy <= r2:
                offsets.append((dy, dx))
    return offsets


def binary_dilate(mask: np.ndarray, radius: int, iterations: int = 1) -> np.ndarray:
    result = np.asarray(mask, dtype=bool)
    if radius <= 0 or iterations <= 0:
        return result
    offsets = ellipse_offsets(radius)
    for _ in range(iterations):
        padded = np.pad(result, radius, mode="constant", constant_values=False)
        expanded = np.zeros_like(result, dtype=bool)
        for dy, dx in offsets:
            expanded |= padded[
                radius + dy : radius + dy + result.shape[0],
                radius + dx : radius + dx + result.shape[1],
            ]
        result = expanded
    return result


def binary_erode(mask: np.ndarray, radius: int, iterations: int = 1) -> np.ndarray:
    result = np.asarray(mask, dtype=bool)
    if radius <= 0 or iterations <= 0:
        return result
    offsets = ellipse_offsets(radius)
    for _ in range(iterations):
        padded = np.pad(result, radius, mode="constant", constant_values=False)
        eroded = np.ones_like(result, dtype=bool)
        for dy, dx in offsets:
            eroded &= padded[
                radius + dy : radius + dy + result.shape[0],
                radius + dx : radius + dx + result.shape[1],
            ]
        result = eroded
    return result


def binary_close(mask: np.ndarray, radius: int, iterations: int = 1) -> np.ndarray:
    return binary_erode(binary_dilate(mask, radius, iterations), radius, iterations)


def manual_threshold_roi(
    lab_frames: np.ndarray,
    threshold: int = 127,
    dilate_radius: int = 0,
    erode_radius: int = 0,
) -> np.ndarray:
    """Create an ROI from a user-chosen threshold and morphology settings."""
    first_l = normalize_to_uint8(lab_frames[0, :, :, 0])
    mask = first_l > int(threshold)
    mask = binary_dilate(mask, dilate_radius)
    mask = binary_erode(mask, erode_radius)
    return mask


def auto_subject_roi(
    lab_frames: np.ndarray,
    black_pixel_threshold: float = 10.0,
    close_radius: int = 1,
    close_iterations: int = 2,
) -> np.ndarray:
    """Automatic subject ROI inspired by the old 6-9-3 route.

    It removes dynamic black background, runs Otsu on first-frame luminance,
    and closes small holes. Activity-based particle filtering can be applied
    later at export time if needed.
    """
    frame_intensity = np.mean(lab_frames, axis=-1) if lab_frames.ndim == 4 else lab_frames
    global_black = np.any(frame_intensity <= black_pixel_threshold, axis=0)
    first_l = normalize_to_uint8(lab_frames[0, :, :, 0])
    valid = ~global_black
    threshold = otsu_threshold(first_l[valid])
    mask = (first_l > threshold) & valid
    mask = binary_close(mask, close_radius, close_iterations)
    mask &= valid
    return mask


def connected_components(mask: np.ndarray) -> list[np.ndarray]:
    mask = np.asarray(mask, dtype=bool)
    visited = np.zeros(mask.shape, dtype=bool)
    components: list[np.ndarray] = []
    height, width = mask.shape

    for start_y, start_x in np.argwhere(mask):
        if visited[start_y, start_x]:
            continue
        coords = []
        queue: deque[tuple[int, int]] = deque([(int(start_y), int(start_x))])
        visited[start_y, start_x] = True
        while queue:
            y, x = queue.popleft()
            coords.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < height and 0 <= nx < width and mask[ny, nx] and not visited[ny, nx]:
                    visited[ny, nx] = True
                    queue.append((ny, nx))
        components.append(np.asarray(coords, dtype=np.int32))

    return components
