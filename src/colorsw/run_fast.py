from __future__ import annotations

import argparse
import json
from pathlib import Path

from .fast_route import run_fast_route_from_lab_npy
from .logging_utils import friendly_error, logged_run
from .video import save_video_as_lab_npy
from .version import __version__


VIDEO_SUFFIXES = {".mp4", ".avi", ".mov", ".mkv", ".wmv", ".m4v"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the ColorSW fast uniform-progress route from a Lab NPY file.",
    )
    parser.add_argument("--config", help="Optional JSON config file.")
    parser.add_argument("--input", help="Input Lab .npy path with shape (T, H, W, 3).")
    parser.add_argument("--output", help="Output directory.")
    parser.add_argument("--classes", type=int, help="Number of luminance classes, 1 to 5.")
    parser.add_argument("--batch-size", type=int, help="Pixel batch size.")
    parser.add_argument("--frames", type=int, help="Number of frames to sample when input is a video.")
    parser.add_argument("--reverse", action="store_true", help="Sample video from end to start.")
    parser.add_argument(
        "--reuse-lab",
        action="store_true",
        help="Reuse OUTPUT/intermediate/input_lab_frames.npy when it already exists.",
    )
    parser.add_argument(
        "--no-save-intermediates",
        action="store_true",
        help="Do not save large intermediate files such as local_delta_by_class.npy and mapped_by_class.npy.",
    )
    parser.add_argument(
        "--no-video",
        action="store_true",
        help="Skip heatmap video rendering and only save numerical results.",
    )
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

        input_path = choose(args.input, config, "input")
        output_dir = choose(args.output, config, "output")
        if not input_path:
            raise ValueError("Missing input path. Provide --input or config key 'input'.")
        if not output_dir:
            raise ValueError("Missing output directory. Provide --output or config key 'output'.")

        n_classes = int(choose(args.classes, config, "classes", 4))
        batch_size = int(choose(args.batch_size, config, "batch_size", 10000))
        sampled_frames = int(choose(args.frames, config, "frames", 200))
        reverse = bool(config.get("reverse", False)) or args.reverse
        reuse_lab = bool(config.get("reuse_lab", False)) or args.reuse_lab
        render_video = bool(config.get("render_video", True)) and not args.no_video
        save_intermediates = bool(config.get("save_intermediates", True)) and not args.no_save_intermediates

        input_path = Path(str(input_path))
        output_dir = Path(str(output_dir))
        with logged_run(output_dir, "Fast route") as logger:
            logger.info("ColorSW version: %s", __version__)
            logger.info("Input: %s", input_path)
            logger.info("Output: %s", output_dir)
            logger.info("Classes: %s, batch_size: %s", n_classes, batch_size)
            logger.info("Save intermediates: %s", save_intermediates)

            analysis_input = input_path
            if input_path.suffix.lower() in VIDEO_SUFFIXES:
                lab_output = output_dir / "intermediate" / "input_lab_frames.npy"
                if reuse_lab and lab_output.exists():
                    logger.info("Reusing existing Lab NPY: %s", lab_output)
                    analysis_input = lab_output
                else:
                    logger.info("Converting video to Lab NPY: %s", input_path)
                    logger.info("Sampled frames: %s, reverse: %s", sampled_frames, reverse)
                    analysis_input = save_video_as_lab_npy(
                        video_path=input_path,
                        output_path=lab_output,
                        num_frames=sampled_frames,
                        reverse=reverse,
                    )
                    logger.info("Lab NPY saved: %s", analysis_input)

            outputs = run_fast_route_from_lab_npy(
                lab_npy_path=analysis_input,
                output_dir=output_dir,
                n_classes=n_classes,
                render_video=render_video,
                batch_size=batch_size,
                save_intermediates=save_intermediates,
            )

            logger.info("Fast route completed.")
            for name, path in outputs.items():
                logger.info("%s: %s", name, Path(path))
        return 0
    except Exception as error:
        print(f"Error: {friendly_error(error)}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
