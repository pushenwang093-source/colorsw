from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np


def load_lab_frames(path: str | Path, mmap_mode: Optional[str] = "r") -> np.ndarray:
    """Load and validate a Lab frame array with shape (T, H, W, 3)."""
    frames = np.load(Path(path), mmap_mode=mmap_mode)
    validate_lab_frames(frames)
    return frames


def validate_lab_frames(frames: np.ndarray) -> None:
    if frames.ndim != 4:
        raise ValueError(f"Expected Lab frames with 4 dimensions, got {frames.shape}.")
    if frames.shape[-1] != 3:
        raise ValueError(f"Expected three Lab channels, got {frames.shape[-1]}.")
    if frames.shape[0] < 1:
        raise ValueError("Expected at least one frame.")


def save_npy(path: str | Path, data: object, allow_pickle: bool = True) -> Path:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    np.save(output_path, data, allow_pickle=allow_pickle)
    return output_path
