"""
VOILA Main Window
Main application window with all panels.
"""

import os
import json
from pathlib import Path

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTabWidget, QFileDialog, QMessageBox, QSplitter,
    QProgressBar, QStatusBar
)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QAction

from .styles import DARK_THEME
from .device_panel import DevicePanel
from .effects_panel import EffectsPanel
from ..audio import AudioEngine


class FileProcessThread(QThread):
    """Background thread for file processing."""

    progress = pyqtSignal(float)
    finished = pyqtSignal(bool)
    error = pyqtSignal(str)

    def __init__(self, engine, input_path, output_path):
        super().__init__()
        self.engine = engine
        self.input_path = str(input_path) if input_path else ""
        self.output_path = str(output_path) if output_path else ""

    def run(self):
        try:
            if not self.input_path or not self.output_path:
                self.error.emit("Invalid file paths")
                self.finished.emit(False)
                return

            success = self.engine.process_file(
                self.input_path,
                self.output_path,
                self._emit_progress
            )
            self.finished.emit(success)
        except Exception as e:
            self.error.emit(str(e))
            self.finished.emit(False)

    def _emit_progress(self, p):
        """Safely emit progress."""
        try:
            self.progress.emit(float(p))
        except:
            pass


class MainWindow(QMainWindow):
    """VOILA Main Application Window."""

    def __init__(self):
        super().__init__()
        self.engine = AudioEngine()
        self.presets_dir = Path.home() / ".voila" / "presets"
        self.presets_dir.mkdir(parents=True, exist_ok=True)

        self._setup_ui()
        self._setup_menu()
        self._connect_signals()

    def _setup_ui(self):
        """Setup the main UI."""
        self.setWindowTitle("VOILA - Voice Integrated Live Audio")
        self.setMinimumSize(1200, 700)
        self.setStyleSheet(DARK_THEME)

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Header
        header = self._create_header()
        main_layout.addWidget(header)

        # Main content with tabs
        self.tabs = QTabWidget()

        # Real-time tab
        realtime_tab = self._create_realtime_tab()
        self.tabs.addTab(realtime_tab, "Real-time Mode")

        # File processing tab
        file_tab = self._create_file_tab()
        self.tabs.addTab(file_tab, "File Processing")

        main_layout.addWidget(self.tabs)

        # Status bar
        self.status_bar = QStatusBar()
        self.status_bar.setStyleSheet("background-color: #16213e; color: #888;")
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

    def _create_header(self) -> QWidget:
        """Create the header section."""
        header = QWidget()
        header.setStyleSheet("background-color: #16213e; padding: 16px;")

        layout = QHBoxLayout(header)

        # Logo/Title
        title_layout = QVBoxLayout()
        title = QLabel("VOILA")
        title.setObjectName("title")
        title.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
        title_layout.addWidget(title)

        subtitle = QLabel("Voice Integrated Live Audio")
        subtitle.setObjectName("subtitle")
        title_layout.addWidget(subtitle)

        layout.addLayout(title_layout)
        layout.addStretch()

        # Quick actions
        presets_btn = QPushButton("Presets")
        presets_btn.clicked.connect(self._show_presets_menu)
        layout.addWidget(presets_btn)

        return header

    def _create_realtime_tab(self) -> QWidget:
        """Create the real-time processing tab."""
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)

        # Splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left panel - Device selection
        self.device_panel = DevicePanel(self.engine)
        self.device_panel.setMaximumWidth(300)
        splitter.addWidget(self.device_panel)

        # Center/Right - Effects panel
        self.effects_panel = EffectsPanel(self.engine)
        splitter.addWidget(self.effects_panel)

        splitter.setSizes([280, 900])
        layout.addWidget(splitter)

        return tab

    def _create_file_tab(self) -> QWidget:
        """Create the file processing tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(24)

        # Input file
        input_group = QWidget()
        input_layout = QHBoxLayout(input_group)
        input_layout.setContentsMargins(0, 0, 0, 0)

        input_label = QLabel("Input File:")
        input_label.setMinimumWidth(100)
        input_layout.addWidget(input_label)

        self.input_path_label = QLabel("No file selected")
        self.input_path_label.setStyleSheet("color: #888;")
        input_layout.addWidget(self.input_path_label, stretch=1)

        browse_input_btn = QPushButton("Browse...")
        browse_input_btn.clicked.connect(self._browse_input)
        input_layout.addWidget(browse_input_btn)

        layout.addWidget(input_group)

        # Output file
        output_group = QWidget()
        output_layout = QHBoxLayout(output_group)
        output_layout.setContentsMargins(0, 0, 0, 0)

        output_label = QLabel("Output File:")
        output_label.setMinimumWidth(100)
        output_layout.addWidget(output_label)

        self.output_path_label = QLabel("No file selected")
        self.output_path_label.setStyleSheet("color: #888;")
        output_layout.addWidget(self.output_path_label, stretch=1)

        browse_output_btn = QPushButton("Browse...")
        browse_output_btn.clicked.connect(self._browse_output)
        output_layout.addWidget(browse_output_btn)

        layout.addWidget(output_group)

        # Progress
        self.file_progress = QProgressBar()
        self.file_progress.setMaximum(100)
        self.file_progress.setValue(0)
        self.file_progress.setTextVisible(True)
        layout.addWidget(self.file_progress)

        # Process button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.process_btn = QPushButton("Process File")
        self.process_btn.setObjectName("primary")
        self.process_btn.setEnabled(False)
        self.process_btn.clicked.connect(self._process_file)
        btn_layout.addWidget(self.process_btn)

        layout.addLayout(btn_layout)

        layout.addStretch()

        # Note
        note = QLabel(
            "Note: The same effects chain from Real-time Mode will be applied to the file."
        )
        note.setStyleSheet("color: #888;")
        layout.addWidget(note)

        return tab

    def _setup_menu(self):
        """Setup the menu bar."""
        menubar = self.menuBar()
        menubar.setStyleSheet("""
            QMenuBar { background-color: #1a1a2e; color: #eaeaea; }
            QMenuBar::item:selected { background-color: #0f3460; }
            QMenu { background-color: #16213e; color: #eaeaea; border: 1px solid #0f3460; }
            QMenu::item:selected { background-color: #0f3460; }
        """)

        # File menu
        file_menu = menubar.addMenu("File")

        new_action = QAction("New Preset", self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self._new_preset)
        file_menu.addAction(new_action)

        save_action = QAction("Save Preset", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self._save_preset)
        file_menu.addAction(save_action)

        load_action = QAction("Load Preset", self)
        load_action.setShortcut("Ctrl+O")
        load_action.triggered.connect(self._load_preset)
        file_menu.addAction(load_action)

        file_menu.addSeparator()

        exit_action = QAction("Exit", self)
        exit_action.setShortcut("Alt+F4")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Help menu
        help_menu = menubar.addMenu("Help")

        about_action = QAction("About VOILA", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _connect_signals(self):
        """Connect all signals."""
        # Device panel signals
        self.device_panel.start_clicked.connect(self._on_start)
        self.device_panel.stop_clicked.connect(self._on_stop)
        self.device_panel.record_clicked.connect(self._on_record)
        self.device_panel.stop_record_clicked.connect(self._on_stop_record)

        # Effects panel signals
        self.effects_panel.effect_added.connect(self._on_effect_added)
        self.effects_panel.effect_removed.connect(self._on_effect_removed)
        self.effects_panel.effect_toggled.connect(self._on_effect_toggled)
        self.effects_panel.effect_param_changed.connect(self._on_effect_param_changed)

    # =============== Event Handlers ===============

    def _on_start(self):
        """Start real-time processing."""
        try:
            self.engine.start()
            self.status_bar.showMessage("Audio processing started")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to start audio: {str(e)}")

    def _on_stop(self):
        """Stop real-time processing."""
        self.engine.stop()
        self.status_bar.showMessage("Audio processing stopped")

    def _on_record(self):
        """Start recording."""
        self.engine.start_recording()
        self.status_bar.showMessage("Recording...")

    def _on_stop_record(self):
        """Stop recording and save."""
        if not self.engine.is_recording:
            return

        audio, duration = self.engine.stop_recording()
        if len(audio) > 0:
            filepath, _ = QFileDialog.getSaveFileName(
                self, "Save Recording",
                str(Path.home() / "recording.wav"),
                "WAV Files (*.wav)"
            )
            if filepath:
                import soundfile as sf
                sf.write(filepath, audio, AudioEngine.SAMPLE_RATE)
                self.status_bar.showMessage(f"Saved recording: {filepath}")
        else:
            self.status_bar.showMessage("No audio recorded")

    def _on_effect_added(self, effect_type: str):
        """Handle effect addition."""
        self.engine.add_effect(effect_type)
        self.effects_panel.refresh()

    def _on_effect_removed(self, index: int):
        """Handle effect removal."""
        self.engine.remove_effect(index)
        self.effects_panel.refresh()

    def _on_effect_toggled(self, index: int, enabled: bool):
        """Handle effect enable/disable."""
        self.engine.update_effect(index, {'enabled': enabled})

    def _on_effect_param_changed(self, index: int, param: str, value):
        """Handle effect parameter change."""
        self.engine.update_effect(index, {param: value})

    # =============== File Processing ===============

    def _browse_input(self):
        """Browse for input file."""
        try:
            filepath, _ = QFileDialog.getOpenFileName(
                self, "Select Input File",
                str(Path.home()),
                "Audio Files (*.wav *.mp3 *.flac *.ogg *.m4a);;All Files (*.*)"
            )
            if filepath:
                self.input_path = str(filepath)
                self.input_path_label.setText(self.input_path)
                self.input_path_label.setStyleSheet("color: #eaeaea;")
                self._check_process_ready()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error selecting file: {e}")

    def _browse_output(self):
        """Browse for output file."""
        try:
            filepath, _ = QFileDialog.getSaveFileName(
                self, "Select Output File",
                str(Path.home() / "output.wav"),
                "WAV Files (*.wav);;All Files (*.*)"
            )
            if filepath:
                # Ensure .wav extension
                if not filepath.lower().endswith('.wav'):
                    filepath += '.wav'
                self.output_path = str(filepath)
                self.output_path_label.setText(self.output_path)
                self.output_path_label.setStyleSheet("color: #eaeaea;")
                self._check_process_ready()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error selecting file: {e}")

    def _check_process_ready(self):
        """Check if ready to process."""
        ready = bool(
            hasattr(self, 'input_path') and self.input_path and
            hasattr(self, 'output_path') and self.output_path
        )
        self.process_btn.setEnabled(ready)

    def _process_file(self):
        """Start file processing."""
        # Validate paths
        if not hasattr(self, 'input_path') or not self.input_path:
            QMessageBox.warning(self, "Warning", "Please select an input file first.")
            return
        if not hasattr(self, 'output_path') or not self.output_path:
            QMessageBox.warning(self, "Warning", "Please select an output file first.")
            return

        self.process_btn.setEnabled(False)
        self.file_progress.setValue(0)
        self.status_bar.showMessage("Processing file...")

        self.process_thread = FileProcessThread(
            self.engine, self.input_path, self.output_path
        )
        self.process_thread.progress.connect(self._on_process_progress, Qt.ConnectionType.QueuedConnection)
        self.process_thread.finished.connect(self._on_process_finished, Qt.ConnectionType.QueuedConnection)
        self.process_thread.error.connect(self._on_process_error, Qt.ConnectionType.QueuedConnection)
        self.process_thread.start()

    def _on_process_progress(self, progress: float):
        """Update progress bar."""
        try:
            self.file_progress.setValue(int(progress * 100))
        except:
            pass

    def _on_process_error(self, error_msg: str):
        """Handle processing error."""
        self.process_btn.setEnabled(True)
        self.status_bar.showMessage(f"Error: {error_msg}")
        QMessageBox.critical(self, "Error", f"Processing error: {error_msg}")

    def _on_process_finished(self, success: bool):
        """Handle processing completion."""
        self.process_btn.setEnabled(True)
        if success:
            self.status_bar.showMessage(f"File saved: {self.output_path}")
            QMessageBox.information(self, "Success", "File processing complete!")
        else:
            self.status_bar.showMessage("Processing failed")

    # =============== Presets ===============

    def _show_presets_menu(self):
        """Show presets menu."""
        # For now, just open load dialog
        self._load_preset()

    def _new_preset(self):
        """Clear all effects."""
        self.engine.clear_effects()
        self.effects_panel.refresh()
        self.status_bar.showMessage("Effects cleared")

    def _save_preset(self):
        """Save current preset."""
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Save Preset",
            str(self.presets_dir / "preset.json"),
            "JSON Files (*.json)"
        )
        if filepath:
            preset = self.engine.save_preset(Path(filepath).stem)
            with open(filepath, 'w') as f:
                json.dump(preset, f, indent=2)
            self.status_bar.showMessage(f"Preset saved: {filepath}")

    def _load_preset(self):
        """Load a preset."""
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Load Preset",
            str(self.presets_dir),
            "JSON Files (*.json)"
        )
        if filepath:
            try:
                with open(filepath, 'r') as f:
                    preset = json.load(f)
                self.engine.load_preset(preset)
                self.effects_panel.refresh()
                self.status_bar.showMessage(f"Preset loaded: {filepath}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to load preset: {str(e)}")

    def _show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self, "About VOILA",
            "<h2>VOILA</h2>"
            "<p><b>Voice Integrated Live Audio</b></p>"
            "<p>Version 1.0.0</p>"
            "<p>A unified voice processing workstation with real-time effects, "
            "recording, and file processing.</p>"
            "<p>Effects: Auto-Tune, Harmonizer, Pitch Shift, Formant Shift, "
            "Robot Voice, Whisper, Telephone, Chorus, Echo, Reverb, Distortion</p>"
        )

    # =============== Cleanup ===============

    def closeEvent(self, event):
        """Handle window close."""
        self.engine.close()
        event.accept()
