from __future__ import annotations

import traceback
from collections.abc import Callable

from PySide6.QtCore import QObject, QRunnable, Signal, Slot


class WorkerSignals(QObject):
    started = Signal(str)
    finished = Signal(str, int)
    failed = Signal(str, str)


class CommandWorker(QRunnable):
    """Run a ColorSW command function in a background thread."""

    def __init__(self, title: str, command: Callable[[list[str]], int], argv: list[str]) -> None:
        super().__init__()
        self.title = title
        self.command = command
        self.argv = argv
        self.signals = WorkerSignals()

    @Slot()
    def run(self) -> None:
        self.signals.started.emit(self.title)
        try:
            code = int(self.command(self.argv) or 0)
            self.signals.finished.emit(self.title, code)
        except Exception:
            self.signals.failed.emit(self.title, traceback.format_exc())

