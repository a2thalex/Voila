"""
VOILA Device Panel
Audio device selection and level meters.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QPushButton, QProgressBar, QGroupBox
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont

from .styles import LEVEL_METER_STYLE


class DevicePanel(QWidget):
    """Audio device selection panel with level meters."""

    device_changed = pyqtSignal()
    start_clicked = pyqtSignal()
    stop_clicked = pyqtSignal()
    record_clicked = pyqtSignal()
    stop_record_clicked = pyqtSignal()

    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.engine = engine
        self._setup_ui()
        self._load_devices()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        # Title
        title = QLabel("Audio I/O")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #00d4ff;")
        layout.addWidget(title)

        # Input device
        input_group = QGroupBox("Input Device")
        input_layout = QVBoxLayout(input_group)

        self.input_combo = QComboBox()
        self.input_combo.currentIndexChanged.connect(self._on_input_changed)
        input_layout.addWidget(self.input_combo)

        # Input level meter
        level_row = QHBoxLayout()
        level_row.addWidget(QLabel("Level:"))
        self.input_meter = QProgressBar()
        self.input_meter.setMaximum(100)
        self.input_meter.setTextVisible(False)
        self.input_meter.setFixedHeight(12)
        self.input_meter.setStyleSheet(LEVEL_METER_STYLE)
        level_row.addWidget(self.input_meter)
        input_layout.addLayout(level_row)

        layout.addWidget(input_group)

        # Output device
        output_group = QGroupBox("Output Device")
        output_layout = QVBoxLayout(output_group)

        self.output_combo = QComboBox()
        self.output_combo.currentIndexChanged.connect(self._on_output_changed)
        output_layout.addWidget(self.output_combo)

        # Output level meter
        level_row2 = QHBoxLayout()
        level_row2.addWidget(QLabel("Level:"))
        self.output_meter = QProgressBar()
        self.output_meter.setMaximum(100)
        self.output_meter.setTextVisible(False)
        self.output_meter.setFixedHeight(12)
        self.output_meter.setStyleSheet(LEVEL_METER_STYLE)
        level_row2.addWidget(self.output_meter)
        output_layout.addLayout(level_row2)

        layout.addWidget(output_group)

        # Control buttons
        controls = QHBoxLayout()

        self.start_btn = QPushButton("Start")
        self.start_btn.setObjectName("primary")
        self.start_btn.clicked.connect(self._on_start)
        controls.addWidget(self.start_btn)

        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("danger")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._on_stop)
        controls.addWidget(self.stop_btn)

        layout.addLayout(controls)

        # Recording section
        record_group = QGroupBox("Recording")
        record_layout = QVBoxLayout(record_group)

        self.record_time = QLabel("00:00")
        self.record_time.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.record_time.setFont(QFont("Consolas", 20))
        self.record_time.setStyleSheet("color: #888;")
        record_layout.addWidget(self.record_time)

        record_btns = QHBoxLayout()
        self.record_btn = QPushButton("Record")
        self.record_btn.setObjectName("danger")
        self.record_btn.setEnabled(False)
        self.record_btn.clicked.connect(self._on_record)
        record_btns.addWidget(self.record_btn)

        self.stop_record_btn = QPushButton("Stop")
        self.stop_record_btn.setEnabled(False)
        self.stop_record_btn.clicked.connect(self._on_stop_record)
        record_btns.addWidget(self.stop_record_btn)

        record_layout.addLayout(record_btns)
        layout.addWidget(record_group)

        layout.addStretch()

        # Level update timer
        self.level_timer = QTimer()
        self.level_timer.timeout.connect(self._update_levels)
        self.level_timer.start(50)  # 20 FPS

        # Recording timer
        self.record_timer = QTimer()
        self.record_timer.timeout.connect(self._update_record_time)
        self.record_elapsed = 0

    def _load_devices(self):
        """Load available audio devices."""
        devices = self.engine.get_devices()

        self.input_combo.clear()
        for dev in devices['inputs']:
            self.input_combo.addItem(dev['name'], dev['index'])

        self.output_combo.clear()
        for dev in devices['outputs']:
            self.output_combo.addItem(dev['name'], dev['index'])

    def _on_input_changed(self, index):
        if index >= 0:
            device_idx = self.input_combo.currentData()
            self.engine.set_input_device(device_idx)
            self.device_changed.emit()

    def _on_output_changed(self, index):
        if index >= 0:
            device_idx = self.output_combo.currentData()
            self.engine.set_output_device(device_idx)
            self.device_changed.emit()

    def _on_start(self):
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.record_btn.setEnabled(True)
        self.start_clicked.emit()

    def _on_stop(self):
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.record_btn.setEnabled(False)
        self.stop_record_btn.setEnabled(False)
        self._on_stop_record()
        self.stop_clicked.emit()

    def _on_record(self):
        self.record_btn.setEnabled(False)
        self.stop_record_btn.setEnabled(True)
        self.record_time.setStyleSheet("color: #e94560;")
        self.record_elapsed = 0
        self.record_timer.start(1000)
        self.record_clicked.emit()

    def _on_stop_record(self):
        self.record_btn.setEnabled(self.engine.is_running)
        self.stop_record_btn.setEnabled(False)
        self.record_time.setStyleSheet("color: #888;")
        self.record_timer.stop()
        self.stop_record_clicked.emit()

    def _update_levels(self):
        """Update level meters."""
        input_pct = min(int(self.engine.input_level * 200), 100)
        output_pct = min(int(self.engine.output_level * 200), 100)
        self.input_meter.setValue(input_pct)
        self.output_meter.setValue(output_pct)

    def _update_record_time(self):
        """Update recording time display."""
        self.record_elapsed += 1
        mins = self.record_elapsed // 60
        secs = self.record_elapsed % 60
        self.record_time.setText(f"{mins:02d}:{secs:02d}")
