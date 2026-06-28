from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


HOT_COLORS = np.asarray(
    [
        [0, 0, 0],
        [80, 0, 0],
        [180, 20, 0],
        [255, 120, 0],
        [255, 220, 40],
        [255, 255, 255],
    ],
    dtype=np.float32,
)


def hot_colormap(values: np.ndarray, valid_mask: np.ndarray | None = None) -> np.ndarray:
    values = np.asarray(values, dtype=np.float32)
    normalized = np.clip(values, 0.0, 1.0)
    scaled = normalized * (len(HOT_COLORS) - 1)
    lower = np.floor(scaled).astype(np.int32)
    upper = np.clip(lower + 1, 0, len(HOT_COLORS) - 1)
    alpha = (scaled - lower)[..., None]
    rgb = HOT_COLORS[lower] * (1.0 - alpha) + HOT_COLORS[upper] * alpha

    if valid_mask is None:
        valid_mask = np.isfinite(values)
    rgb[~valid_mask] = 0
    return np.clip(rgb, 0, 255).astype(np.uint8)


def parse_frame_indices(text: str | None, frame_count: int) -> list[int]:
    if text:
        indices = [int(part.strip()) for part in text.split(",") if part.strip()]
    else:
        indices = sorted(set([0, frame_count // 2, frame_count - 1]))
    return [idx for idx in indices if 0 <= idx < frame_count]


def parse_points(text: str | None) -> list[tuple[int, int]]:
    if not text:
        return []
    points = []
    for part in text.split(";"):
        part = part.strip()
        if not part:
            continue
        x_text, y_text = part.split(",")
        points.append((int(x_text), int(y_text)))
    return points


def auto_points(class_map: np.ndarray, count: int = 4) -> list[tuple[int, int]]:
    points: list[tuple[int, int]] = []
    classes = sorted(int(value) for value in np.unique(class_map) if int(value) > 0)
    for class_idx in classes:
        positions = np.argwhere(class_map == class_idx)
        if len(positions) == 0:
            continue
        y, x = positions[len(positions) // 2]
        points.append((int(x), int(y)))
        if len(points) >= count:
            break
    return points


def save_heatmap_png(frame: np.ndarray, output_path: Path) -> None:
    valid = np.isfinite(frame)
    rgb = hot_colormap(np.nan_to_num(frame, nan=0.0), valid)
    Image.fromarray(rgb, mode="RGB").save(output_path)


def draw_curve(values: np.ndarray, output_path: Path, title: str) -> None:
    width = 900
    height = 520
    margin_left = 70
    margin_right = 30
    margin_top = 50
    margin_bottom = 60

    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)

    x0, y0 = margin_left, height - margin_bottom
    x1, y1 = width - margin_right, margin_top
    draw.rectangle([x0, y1, x1, y0], outline=(0, 0, 0), width=1)
    draw.text((margin_left, 18), title, fill=(0, 0, 0))
    draw.text((margin_left, height - 35), "frame index", fill=(0, 0, 0))
    draw.text((10, margin_top), "progress", fill=(0, 0, 0))

    values = np.asarray(values, dtype=np.float32)
    if values.size == 0:
        image.save(output_path)
        return

    valid = np.isfinite(values)
    clipped = np.clip(np.nan_to_num(values, nan=0.0), 0.0, 1.0)
    if clipped.size == 1:
        points = [(x0, y0 - int(clipped[0] * (y0 - y1)))] if valid[0] else []
    else:
        xs = np.linspace(x0, x1, clipped.size)
        ys = y0 - clipped * (y0 - y1)
        points = [(int(x), int(y)) if ok else None for x, y, ok in zip(xs, ys, valid)]

    for tick in np.linspace(0, 1, 6):
        y = int(y0 - tick * (y0 - y1))
        draw.line([(x0 - 5, y), (x0, y)], fill=(0, 0, 0))
        draw.text((20, y - 7), f"{tick:.1f}", fill=(0, 0, 0))

    current_segment = []
    for point in points:
        if point is None:
            if len(current_segment) > 1:
                draw.line(current_segment, fill=(220, 40, 20), width=3)
            current_segment = []
            continue
        current_segment.append(point)
    if len(current_segment) > 1:
        draw.line(current_segment, fill=(220, 40, 20), width=3)

    for point in points:
        if point is not None:
            draw.ellipse([point[0] - 3, point[1] - 3, point[0] + 3, point[1] + 3], fill=(30, 80, 180))

    image.save(output_path)


def write_point_csv(values: np.ndarray, output_path: Path) -> None:
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["frame", "progress"])
        for frame_idx, value in enumerate(values):
            writer.writerow([frame_idx, float(value)])


def inspect_fast_output(
    output_dir: str | Path,
    inspect_dir: str | Path | None = None,
    frames: str | None = None,
    points: str | None = None,
    heatmap_file: str = "progress_heatmaps.npy",
    class_map_file: str = "class_map.npy",
) -> list[Path]:
    output_dir = Path(output_dir)
    inspect_dir = Path(inspect_dir) if inspect_dir else output_dir / "inspect"
    inspect_dir.mkdir(parents=True, exist_ok=True)

    heatmaps = np.load(output_dir / heatmap_file, mmap_mode="r")
    class_map_path = output_dir / class_map_file
    if class_map_path.exists():
        class_map = np.load(class_map_path)
    else:
        class_map = np.isfinite(np.asarray(heatmaps[0])).astype(np.uint8)
    frame_count, height, width = heatmaps.shape

    written: list[Path] = []
    for frame_idx in parse_frame_indices(frames, frame_count):
        path = inspect_dir / f"heatmap_frame_{frame_idx:04d}.png"
        save_heatmap_png(np.asarray(heatmaps[frame_idx]), path)
        written.append(path)

    selected_points = parse_points(points) or auto_points(class_map)
    for x, y in selected_points:
        if not (0 <= x < width and 0 <= y < height):
            print(f"Skipping point outside image: ({x}, {y})")
            continue
        values = np.asarray(heatmaps[:, y, x], dtype=np.float32)
        curve_path = inspect_dir / f"point_x{x}_y{y}_progress.png"
        csv_path = inspect_dir / f"point_x{x}_y{y}_progress.csv"
        draw_curve(values, curve_path, f"Pixel ({x}, {y}) progress")
        write_point_csv(values, csv_path)
        written.extend([curve_path, csv_path])

    return written


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Export quick inspection PNGs for a fast-route output folder.")
    parser.add_argument("--output", required=True, help="Fast-route output directory.")
    parser.add_argument("--inspect-dir", help="Directory for inspection images. Defaults to OUTPUT/inspect.")
    parser.add_argument("--frames", help="Comma-separated frame indices, e.g. 0,10,19. Defaults to first/middle/last.")
    parser.add_argument("--points", help="Semicolon-separated x,y points, e.g. 100,100;300,200. Defaults to auto points.")
    parser.add_argument("--heatmap-file", default="progress_heatmaps.npy", help="Heatmap NPY file inside output directory.")
    parser.add_argument("--class-map-file", default="class_map.npy", help="Class map NPY file inside output directory.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    written = inspect_fast_output(
        args.output,
        args.inspect_dir,
        args.frames,
        args.points,
        args.heatmap_file,
        args.class_map_file,
    )
    print("Inspection export completed.")
    for path in written:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
