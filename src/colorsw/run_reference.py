from __future__ import annotations

import argparse
import json
from pathlib import Path

from .logging_utils import friendly_error, logged_run
from .reference_route import run_reference_route_from_lab_npy
from .run_fast import VIDEO_SUFFIXES
from .video import save_video_as_lab_npy
from .version import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the ColorSW general non-uniform reference/Viterbi route.")
    parser.add_argument("--config", help="Optional JSON config file.")
    parser.add_argument("--reference", help="Reference Lab NPY path.")
    parser.add_argument("--target", help="Target Lab NPY path.")
    parser.add_argument("--output", help="Output directory.")
    parser.add_argument("--classes", type=int, help="Number of luminance classes, 1 to 5.")
    parser.add_argument("--pixel-batch-size", type=int, help="Pixel batch size.")
    parser.add_argument("--max-pixels-per-class", type=int, help="Optional smoke-test limit per class.")
    parser.add_argument("--max-state-jump", type=int, help="Largest allowed reference-state jump per frame.")
    parser.add_argument("--transition-weight", type=float, help="Transition cost weight.")
    parser.add_argument("--reference-frames", type=int, help="Number of frames to sample when reference is a video.")
    parser.add_argument("--target-frames", type=int, help="Number of frames to sample when target is a video.")
    parser.add_argument("--reference-reverse", action="store_true", help="Sample reference video from end to start.")
    parser.add_argument("--target-reverse", action="store_true", help="Sample target video from end to start.")
    parser.add_argument(
        "--reuse-lab",
        action="store_true",
        help="Reuse OUTPUT/intermediate reference/target Lab NPY files when they already exist.",
    )
    parser.add_argument(
        "--no-save-intermediates",
        action="store_true",
        help="Do not save large intermediate files such as reference_tube.npy and path_shards.",
    )
    parser.add_argument("--render-video", action="store_true", help="Render heatmap video if OpenCV is available.")
    return parser


def load_config(path: str | None) -> dict[str, object]:
    if not path:
        return {}
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def choose(cli_value: object, config: dict[str, object], key: str, default: object = None) -> object:
    if cli_value is not None:
        return cli_value
    return config.get(key, default)


def main(argv: list[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
        config = load_config(args.config)

        reference = choose(args.reference, config, "reference")
        target = choose(args.target, config, "target")
        output = choose(args.output, config, "output")
        if not reference:
            raise ValueError("Missing reference path. Provide --reference or config key 'reference'.")
        if not target:
            raise ValueError("Missing target path. Provide --target or config key 'target'.")
        if not output:
            raise ValueError("Missing output directory. Provide --output or config key 'output'.")

        output_dir = Path(str(output))
        output_dir.mkdir(parents=True, exist_ok=True)
        intermediate_dir = output_dir / "intermediate"
        reference_path = Path(str(reference))
        target_path = Path(str(target))
        reference_analysis_input = reference_path
        target_analysis_input = target_path

        reference_frames = int(choose(args.reference_frames, config, "reference_frames", 200))
        target_frames = int(choose(args.target_frames, config, "target_frames", 200))
        reference_reverse = bool(config.get("reference_reverse", False)) or args.reference_reverse
        target_reverse = bool(config.get("target_reverse", False)) or args.target_reverse
        reuse_lab = bool(config.get("reuse_lab", False)) or args.reuse_lab
        save_intermediates = bool(config.get("save_intermediates", True)) and not args.no_save_intermediates

        with logged_run(output_dir, "Reference route") as logger:
            logger.info("ColorSW version: %s", __version__)
            logger.info("Reference: %s", reference_path)
            logger.info("Target: %s", target_path)
            logger.info("Output: %s", output_dir)
            logger.info("Save intermediates: %s", save_intermediates)

            if reference_path.suffix.lower() in VIDEO_SUFFIXES:
                reference_analysis_input = intermediate_dir / "reference_lab_frames.npy"
                if reuse_lab and reference_analysis_input.exists():
                    logger.info("Reusing reference Lab NPY: %s", reference_analysis_input)
                else:
                    logger.info("Converting reference video to Lab NPY: %s", reference_path)
                    save_video_as_lab_npy(
                        video_path=reference_path,
                        output_path=reference_analysis_input,
                        num_frames=reference_frames,
                        reverse=reference_reverse,
                    )
                    logger.info("Reference Lab NPY saved: %s", reference_analysis_input)

            if target_path.suffix.lower() in VIDEO_SUFFIXES:
                target_analysis_input = intermediate_dir / "target_lab_frames.npy"
                if reuse_lab and target_analysis_input.exists():
                    logger.info("Reusing target Lab NPY: %s", target_analysis_input)
                else:
                    logger.info("Converting target video to Lab NPY: %s", target_path)
                    save_video_as_lab_npy(
                        video_path=target_path,
                        output_path=target_analysis_input,
                        num_frames=target_frames,
                        reverse=target_reverse,
                    )
                    logger.info("Target Lab NPY saved: %s", target_analysis_input)

            outputs = run_reference_route_from_lab_npy(
                reference_npy_path=reference_analysis_input,
                target_npy_path=target_analysis_input,
                output_dir=output_dir,
                n_classes=int(choose(args.classes, config, "classes", 4)),
                pixel_batch_size=int(choose(args.pixel_batch_size, config, "pixel_batch_size", 2000)),
                max_pixels_per_class=choose(args.max_pixels_per_class, config, "max_pixels_per_class"),
                max_state_jump=int(choose(args.max_state_jump, config, "max_state_jump", 4)),
                transition_weight=float(choose(args.transition_weight, config, "transition_weight", 1.0)),
                render_video=bool(config.get("render_video", False)) or args.render_video,
                save_intermediates=save_intermediates,
            )

            logger.info("Reference route completed.")
            for name, path in outputs.items():
                logger.info("%s: %s", name, Path(path))
        return 0
    except Exception as error:
        print(f"Error: {friendly_error(error)}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
