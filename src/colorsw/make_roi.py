from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .io import load_lab_frames
from .logging_utils import friendly_error, logged_run
from .roi import (
    auto_subject_roi,
    load_tif_roi,
    manual_threshold_roi,
    roi_from_class_map,
    save_tif_roi,
)


def parse_classes(text: str) -> list[int]:
    return [int(part.strip()) for part in text.split(",") if part.strip()]


def mask_summary(mask: np.ndarray) -> dict[str, object]:
    height, width = mask.shape
    kept = int(np.count_nonzero(mask))
    total = int(mask.size)
    return {
        "shape": [height, width],
        "kept_pixels": kept,
        "total_pixels": total,
        "kept_fraction": kept / total if total else 0.0,
    }


def write_metadata(path: Path, metadata: dict[str, object]) -> None:
    with path.open("w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=2)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create or standardize ColorSW ROI tif masks.")
    subparsers = parser.add_subparsers(dest="method", required=True)

    auto_parser = subparsers.add_parser("auto-subject", help="Automatic subject ROI, inspired by 6-9-3.")
    auto_parser.add_argument("--input", required=True, help="Input Lab NPY.")
    auto_parser.add_argument("--output", required=True, help="Output ROI tif path.")
    auto_parser.add_argument("--black-threshold", type=float, default=10.0)
    auto_parser.add_argument("--close-radius", type=int, default=1)
    auto_parser.add_argument("--close-iterations", type=int, default=2)

    manual_parser = subparsers.add_parser("manual-threshold", help="Threshold + morphology ROI, compatible with 6-9 logic.")
    manual_parser.add_argument("--input", required=True, help="Input Lab NPY.")
    manual_parser.add_argument("--output", required=True, help="Output ROI tif path.")
    manual_parser.add_argument("--threshold", type=int, default=127)
    manual_parser.add_argument("--dilate-radius", type=int, default=0)
    manual_parser.add_argument("--erode-radius", type=int, default=0)

    class_parser = subparsers.add_parser("class", help="Create ROI from selected classes.")
    class_parser.add_argument("--class-map", required=True, help="class_map.npy path.")
    class_parser.add_argument("--classes", required=True, help="Comma-separated class ids, e.g. 1,2.")
    class_parser.add_argument("--output", required=True, help="Output ROI tif path.")

    import_parser = subparsers.add_parser("import-tif", help="Import and standardize an existing black-white tif ROI.")
    import_parser.add_argument("--input", required=True, help="Input tif ROI.")
    import_parser.add_argument("--output", required=True, help="Output standardized ROI tif path.")
    import_parser.add_argument("--shape", help="Optional output shape as HEIGHT,WIDTH.")

    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
        output_path = Path(args.output)
        with logged_run(output_path.parent, "Make ROI") as logger:
            if args.method == "auto-subject":
                lab_frames = load_lab_frames(args.input, mmap_mode="r")
                mask = auto_subject_roi(
                    lab_frames,
                    black_pixel_threshold=args.black_threshold,
                    close_radius=args.close_radius,
                    close_iterations=args.close_iterations,
                )
                metadata = {
                    "method": args.method,
                    "input": args.input,
                    "black_threshold": args.black_threshold,
                    "close_radius": args.close_radius,
                    "close_iterations": args.close_iterations,
                }
            elif args.method == "manual-threshold":
                lab_frames = load_lab_frames(args.input, mmap_mode="r")
                mask = manual_threshold_roi(
                    lab_frames,
                    threshold=args.threshold,
                    dilate_radius=args.dilate_radius,
                    erode_radius=args.erode_radius,
                )
                metadata = {
                    "method": args.method,
                    "input": args.input,
                    "threshold": args.threshold,
                    "dilate_radius": args.dilate_radius,
                    "erode_radius": args.erode_radius,
                }
            elif args.method == "class":
                class_map = np.load(args.class_map)
                selected_classes = parse_classes(args.classes)
                mask = roi_from_class_map(class_map, selected_classes)
                metadata = {
                    "method": args.method,
                    "class_map": args.class_map,
                    "classes": selected_classes,
                }
            elif args.method == "import-tif":
                shape = None
                if args.shape:
                    height_text, width_text = args.shape.split(",")
                    shape = (int(height_text), int(width_text))
                mask = load_tif_roi(args.input, shape=shape)
                metadata = {
                    "method": args.method,
                    "input": args.input,
                    "shape": list(shape) if shape else None,
                }
            else:
                raise ValueError(f"Unsupported method: {args.method}")

            save_tif_roi(mask, output_path)
            metadata.update(mask_summary(mask))
            write_metadata(output_path.with_suffix(".json"), metadata)
            logger.info("ROI saved.")
            logger.info("%s", output_path)
            logger.info("%s", output_path.with_suffix(".json"))
            logger.info("kept_pixels=%s kept_fraction=%.4f", metadata["kept_pixels"], metadata["kept_fraction"])
        return 0
    except Exception as error:
        print(f"Error: {friendly_error(error)}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
