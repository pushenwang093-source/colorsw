from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QThreadPool
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from colorsw import export_result, inspect_fast, make_roi, run_fast, run_reference
from colorsw.version import __version__

from .workers import CommandWorker


def add_file_picker(layout: QFormLayout, label: str, mode: str = "file") -> QLineEdit:
    row = QWidget()
    row_layout = QHBoxLayout(row)
    row_layout.setContentsMargins(0, 0, 0, 0)
    edit = QLineEdit()
    button = QPushButton("浏览")
    row_layout.addWidget(edit)
    row_layout.addWidget(button)

    def browse() -> None:
        if mode == "dir":
            path = QFileDialog.getExistingDirectory(row, label)
        elif mode == "save":
            path, _ = QFileDialog.getSaveFileName(row, label)
        else:
            path, _ = QFileDialog.getOpenFileName(row, label)
        if path:
            edit.setText(path)

    button.clicked.connect(browse)
    layout.addRow(label, row)
    return edit


def add_spin(layout: QFormLayout, label: str, value: int, minimum: int = 1, maximum: int = 1_000_000) -> QSpinBox:
    spin = QSpinBox()
    spin.setRange(minimum, maximum)
    spin.setValue(value)
    layout.addRow(label, spin)
    return spin


class FastPage(QWidget):
    def __init__(self, run_command) -> None:
        super().__init__()
        self.run_command = run_command
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.input_edit = add_file_picker(form, "输入 mp4/npy")
        self.output_edit = add_file_picker(form, "输出目录", "dir")
        self.classes_spin = add_spin(form, "Class 数量", 4, 1, 5)
        self.frames_spin = add_spin(form, "视频抽帧数", 200, 1, 100000)
        self.batch_spin = add_spin(form, "批大小", 20000, 1, 1000000)
        self.reverse_check = QCheckBox("倒序视频")
        self.reuse_check = QCheckBox("复用已转换 Lab")
        self.no_intermediate_check = QCheckBox("不保存大型中间文件")
        self.no_video_check = QCheckBox("不导出 mp4 视频")
        self.no_video_check.setChecked(True)
        form.addRow("", self.reverse_check)
        form.addRow("", self.reuse_check)
        form.addRow("", self.no_intermediate_check)
        form.addRow("", self.no_video_check)
        layout.addLayout(form)
        button = QPushButton("运行快速路线")
        button.clicked.connect(self.run)
        layout.addWidget(button)
        layout.addStretch()

    def run(self) -> None:
        argv = [
            "--input", self.input_edit.text(),
            "--output", self.output_edit.text(),
            "--classes", str(self.classes_spin.value()),
            "--frames", str(self.frames_spin.value()),
            "--batch-size", str(self.batch_spin.value()),
        ]
        if self.reverse_check.isChecked():
            argv.append("--reverse")
        if self.reuse_check.isChecked():
            argv.append("--reuse-lab")
        if self.no_intermediate_check.isChecked():
            argv.append("--no-save-intermediates")
        if self.no_video_check.isChecked():
            argv.append("--no-video")
        self.run_command("快速路线", run_fast.main, argv)


class ReferencePage(QWidget):
    def __init__(self, run_command) -> None:
        super().__init__()
        self.run_command = run_command
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.reference_edit = add_file_picker(form, "Reference mp4/npy")
        self.target_edit = add_file_picker(form, "Target mp4/npy")
        self.output_edit = add_file_picker(form, "输出目录", "dir")
        self.classes_spin = add_spin(form, "Class 数量", 4, 1, 5)
        self.ref_frames_spin = add_spin(form, "Reference 抽帧数", 200)
        self.target_frames_spin = add_spin(form, "Target 抽帧数", 200)
        self.batch_spin = add_spin(form, "像素批大小", 2000)
        self.max_pixels_spin = add_spin(form, "每类最多像素(0为不限)", 0, 0)
        self.jump_spin = add_spin(form, "最大状态跳跃", 4, 0, 1000)
        self.ref_reverse_check = QCheckBox("Reference 倒序")
        self.target_reverse_check = QCheckBox("Target 倒序")
        self.reuse_check = QCheckBox("复用已转换 Lab")
        self.no_intermediate_check = QCheckBox("不保存大型中间文件")
        form.addRow("", self.ref_reverse_check)
        form.addRow("", self.target_reverse_check)
        form.addRow("", self.reuse_check)
        form.addRow("", self.no_intermediate_check)
        layout.addLayout(form)
        button = QPushButton("运行慢速路线")
        button.clicked.connect(self.run)
        layout.addWidget(button)
        layout.addStretch()

    def run(self) -> None:
        argv = [
            "--reference", self.reference_edit.text(),
            "--target", self.target_edit.text(),
            "--output", self.output_edit.text(),
            "--classes", str(self.classes_spin.value()),
            "--reference-frames", str(self.ref_frames_spin.value()),
            "--target-frames", str(self.target_frames_spin.value()),
            "--pixel-batch-size", str(self.batch_spin.value()),
            "--max-state-jump", str(self.jump_spin.value()),
        ]
        if self.max_pixels_spin.value() > 0:
            argv.extend(["--max-pixels-per-class", str(self.max_pixels_spin.value())])
        if self.ref_reverse_check.isChecked():
            argv.append("--reference-reverse")
        if self.target_reverse_check.isChecked():
            argv.append("--target-reverse")
        if self.reuse_check.isChecked():
            argv.append("--reuse-lab")
        if self.no_intermediate_check.isChecked():
            argv.append("--no-save-intermediates")
        self.run_command("慢速路线", run_reference.main, argv)


class RoiPage(QWidget):
    def __init__(self, run_command) -> None:
        super().__init__()
        self.run_command = run_command
        layout = QVBoxLayout(self)

        self.method_combo = QComboBox()
        self.method_combo.addItems(["auto-subject", "manual-threshold", "class", "import-tif"])
        method_row = QFormLayout()
        method_row.addRow("ROI 方法", self.method_combo)
        layout.addLayout(method_row)

        self.stack = QStackedWidget()
        self.auto_page = QWidget()
        self.manual_page = QWidget()
        self.class_page = QWidget()
        self.import_page = QWidget()
        self.stack.addWidget(self.auto_page)
        self.stack.addWidget(self.manual_page)
        self.stack.addWidget(self.class_page)
        self.stack.addWidget(self.import_page)
        layout.addWidget(self.stack)

        auto_form = QFormLayout(self.auto_page)
        self.auto_input_edit = add_file_picker(auto_form, "输入 Lab npy")
        self.auto_output_edit = add_file_picker(auto_form, "输出 ROI tif", "save")
        self.black_spin = QDoubleSpinBox()
        self.black_spin.setRange(0.0, 255.0)
        self.black_spin.setValue(10.0)
        self.black_spin.setDecimals(2)
        auto_form.addRow("黑区阈值", self.black_spin)
        self.close_radius_spin = add_spin(auto_form, "闭运算半径", 1, 0, 50)
        self.close_iterations_spin = add_spin(auto_form, "闭运算次数", 2, 0, 20)

        manual_form = QFormLayout(self.manual_page)
        self.manual_input_edit = add_file_picker(manual_form, "输入 Lab npy")
        self.manual_output_edit = add_file_picker(manual_form, "输出 ROI tif", "save")
        self.threshold_spin = add_spin(manual_form, "阈值", 127, 0, 255)
        self.dilate_spin = add_spin(manual_form, "膨胀半径", 0, 0, 50)
        self.erode_spin = add_spin(manual_form, "腐蚀半径", 0, 0, 50)

        class_form = QFormLayout(self.class_page)
        self.class_map_edit = add_file_picker(class_form, "输入 class_map.npy")
        self.class_output_edit = add_file_picker(class_form, "输出 ROI tif", "save")
        self.classes_edit = QLineEdit("2,3")
        class_form.addRow("Class 列表", self.classes_edit)

        import_form = QFormLayout(self.import_page)
        self.import_input_edit = add_file_picker(import_form, "输入 ROI tif")
        self.import_output_edit = add_file_picker(import_form, "输出标准化 ROI tif", "save")

        self.method_combo.currentIndexChanged.connect(self.stack.setCurrentIndex)
        button = QPushButton("生成 ROI")
        button.clicked.connect(self.run)
        layout.addWidget(button)
        layout.addStretch()

    def run(self) -> None:
        method = self.method_combo.currentText()
        if method == "auto-subject":
            argv = [
                method,
                "--input", self.auto_input_edit.text(),
                "--output", self.auto_output_edit.text(),
                "--black-threshold", str(self.black_spin.value()),
                "--close-radius", str(self.close_radius_spin.value()),
                "--close-iterations", str(self.close_iterations_spin.value()),
            ]
        elif method == "manual-threshold":
            argv = [
                method,
                "--input", self.manual_input_edit.text(),
                "--output", self.manual_output_edit.text(),
                "--threshold", str(self.threshold_spin.value()),
                "--dilate-radius", str(self.dilate_spin.value()),
                "--erode-radius", str(self.erode_spin.value()),
            ]
        elif method == "class":
            argv = [
                method,
                "--class-map", self.class_map_edit.text(),
                "--classes", self.classes_edit.text(),
                "--output", self.class_output_edit.text(),
            ]
        else:
            argv = [
                method,
                "--input", self.import_input_edit.text(),
                "--output", self.import_output_edit.text(),
            ]
        self.run_command("ROI", make_roi.main, argv)


class ExportPage(QWidget):
    def __init__(self, run_command) -> None:
        super().__init__()
        self.run_command = run_command
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.output_edit = add_file_picker(form, "已计算结果目录", "dir")
        self.export_edit = add_file_picker(form, "导出保存目录", "dir")
        self.roi_edit = add_file_picker(form, "ROI tif")
        self.route_combo = QComboBox()
        self.route_combo.addItems(["auto", "fast", "reference"])
        self.frames_edit = QLineEdit("")
        self.frames_hint = QLabel("示例：0,10,19；留空时默认导出首帧、中间帧、末帧。帧编号从 0 开始。")
        self.png_all_check = QCheckBox("导出所有 PNG 帧")
        self.no_npy_check = QCheckBox("不导出 masked_heatmaps.npy")
        form.addRow("路线", self.route_combo)
        form.addRow("PNG 帧列表", self.frames_edit)
        form.addRow("", self.frames_hint)
        form.addRow("", self.png_all_check)
        form.addRow("", self.no_npy_check)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        export_button = QPushButton("导出结果")
        inspect_button = QPushButton("导出检查图")
        export_button.clicked.connect(self.run_export)
        inspect_button.clicked.connect(self.run_inspect)
        buttons.addWidget(export_button)
        buttons.addWidget(inspect_button)
        layout.addLayout(buttons)
        layout.addStretch()

    def run_export(self) -> None:
        argv = [
            "--output", self.output_edit.text(),
            "--export-dir", self.export_edit.text(),
            "--route", self.route_combo.currentText(),
        ]
        if self.roi_edit.text():
            argv.extend(["--roi", self.roi_edit.text()])
        if self.frames_edit.text():
            argv.extend(["--frames", self.frames_edit.text()])
        if self.png_all_check.isChecked():
            argv.append("--png-all")
        if self.no_npy_check.isChecked():
            argv.append("--no-npy")
        self.run_command("导出结果", export_result.main, argv)

    def run_inspect(self) -> None:
        argv = ["--output", self.output_edit.text()]
        if self.route_combo.currentText() == "reference":
            argv.extend(["--heatmap-file", "state_heatmaps.npy", "--class-map-file", "target_class_map.npy"])
        if self.frames_edit.text():
            argv.extend(["--frames", self.frames_edit.text()])
        self.run_command("导出检查图", inspect_fast.main, argv)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"ColorSW {__version__}")
        self.resize(980, 720)
        self.thread_pool = QThreadPool.globalInstance()

        central = QWidget()
        layout = QVBoxLayout(central)
        tabs = QTabWidget()
        tabs.addTab(FastPage(self.run_command), "快速路线")
        tabs.addTab(ReferencePage(self.run_command), "慢速路线")
        tabs.addTab(RoiPage(self.run_command), "ROI")
        tabs.addTab(ExportPage(self.run_command), "导出/检查")
        layout.addWidget(tabs, stretch=3)

        layout.addWidget(QLabel("运行日志"))
        self.log_edit = QTextEdit()
        self.log_edit.setReadOnly(True)
        layout.addWidget(self.log_edit, stretch=1)
        self.setCentralWidget(central)

    def append_log(self, text: str) -> None:
        self.log_edit.append(text)

    def run_command(self, title, command, argv: list[str]) -> None:
        if any(value == "" for value in argv):
            QMessageBox.warning(self, "参数缺失", "请先填写必要路径。")
            return
        self.append_log(f"> {title}")
        self.append_log("  " + " ".join(argv))
        worker = CommandWorker(title, command, argv)
        worker.signals.started.connect(lambda name: self.append_log(f"{name} 已启动"))
        worker.signals.finished.connect(self.on_finished)
        worker.signals.failed.connect(self.on_failed)
        self.thread_pool.start(worker)

    def on_finished(self, title: str, code: int) -> None:
        self.append_log(f"{title} 完成，返回码 {code}")
        if code != 0:
            QMessageBox.warning(self, "运行未成功", f"{title} 返回码为 {code}，请查看输出目录 run.log。")

    def on_failed(self, title: str, detail: str) -> None:
        self.append_log(f"{title} 异常：\n{detail}")
        QMessageBox.critical(self, "运行异常", f"{title} 出现异常，请查看日志。")


def run_app() -> int:
    app = QApplication([])
    window = MainWindow()
    window.show()
    return app.exec()
