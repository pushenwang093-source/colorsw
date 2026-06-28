from __future__ import annotations

from pathlib import Path

import numpy as np

try:
    import cv2
except ModuleNotFoundError:
    cv2 = None


def sample_frame_indices(total_frames: int, num_frames: int, reverse: bool = False) -> np.ndarray:
    if total_frames <= 0:
        raise ValueError("Video contains no readable frames.")
    if num_frames <= 0:
        raise ValueError("num_frames must be positive.")

    frame_count = min(num_frames, total_frames)
    if reverse:
        return np.linspace(total_frames - 1, 0, frame_count, dtype=int)
    return np.linspace(0, total_frames - 1, frame_count, dtype=int)


def video_to_lab_frames(video_path: str | Path, num_frames: int = 100, reverse: bool = False) -> np.ndarray:
    """Uniformly sample a video and convert BGR frames to OpenCV Lab float32."""
    if cv2 is None:
        raise RuntimeError("OpenCV is required to read videos. Install opencv-python or use a Lab NPY input.")

    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise ValueError(f"Could not open video: {video_path}")

    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    indices = sample_frame_indices(total_frames, num_frames, reverse=reverse)
    lab_frames = []

    try:
        for frame_idx in indices:
            capture.set(cv2.CAP_PROP_POS_FRAMES, int(frame_idx))
            ok, frame = capture.read()
            if not ok:
                continue
            lab_frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2Lab).astype(np.float32))
    finally:
        capture.release()

    if not lab_frames:
        raise ValueError(f"No frames could be read from video: {video_path}")

    return np.asarray(lab_frames, dtype=np.float32)


def save_video_as_lab_npy(
    video_path: str | Path,
    output_path: str | Path,
    num_frames: int = 100,
    reverse: bool = False,
) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    np.save(output_path, video_to_lab_frames(video_path, num_frames, reverse))
    return output_path
