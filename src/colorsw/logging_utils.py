from __future__ import annotations

import logging
import sys
import time
import traceback
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


def setup_run_logger(output_dir: str | Path, name: str = "colorsw") -> logging.Logger:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    file_handler = logging.FileHandler(output_dir / "run.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(stream_handler)
    return logger


@contextmanager
def logged_run(output_dir: str | Path, title: str) -> Iterator[logging.Logger]:
    logger = setup_run_logger(output_dir)
    start = time.perf_counter()
    logger.info("%s started.", title)
    try:
        yield logger
    except Exception as error:
        logger.error("%s failed: %s", title, error)
        logger.error(traceback.format_exc())
        raise
    finally:
        elapsed = time.perf_counter() - start
        logger.info("%s finished in %.2f seconds.", title, elapsed)


def friendly_error(error: Exception) -> str:
    text = str(error)
    if isinstance(error, FileNotFoundError):
        return f"找不到文件或目录：{text}。请检查路径是否写对，路径里有空格时请加引号。"
    if isinstance(error, PermissionError):
        return f"没有权限写入或读取：{text}。请换一个输出目录，或关闭正在占用该文件的程序。"
    if isinstance(error, MemoryError):
        return "内存不足。请减少抽帧数量、降低图片尺寸，或使用 --no-save-intermediates。"
    if "Could not open video" in text:
        return f"无法打开视频：{text}。请确认视频路径正确，格式受 OpenCV 支持，文件没有被其他程序占用。"
    if "Expected Lab frames" in text:
        return f"输入数据格式不符合要求：{text}。Lab NPY 应为形状 (帧数, 高度, 宽度, 3)。"
    if "spatial shapes differ" in text:
        return f"参考数据和目标数据尺寸不一致：{text}。慢速路线要求 reference 和 target 的图像高宽一致。"
    return text
