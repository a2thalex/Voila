"""
VOILA UI Styles
Modern dark theme styling for PyQt6 widgets.
"""

DARK_THEME = """
QMainWindow, QWidget {
    background-color: #1a1a2e;
    color: #eaeaea;
    font-family: 'Segoe UI', Arial, sans-serif;
}

QLabel {
    color: #eaeaea;
}

QLabel#title {
    font-size: 24px;
    font-weight: bold;
    color: #00d4ff;
}

QLabel#subtitle {
    font-size: 12px;
    color: #888;
}

QPushButton {
    background-color: #16213e;
    color: #eaeaea;
    border: 1px solid #0f3460;
    border-radius: 6px;
    padding: 8px 16px;
    font-size: 13px;
}

QPushButton:hover {
    background-color: #0f3460;
    border-color: #00d4ff;
}

QPushButton:pressed {
    background-color: #0a2540;
}

QPushButton:disabled {
    background-color: #1a1a2e;
    color: #555;
    border-color: #333;
}

QPushButton#primary {
    background-color: #00d4ff;
    color: #1a1a2e;
    border: none;
    font-weight: bold;
}

QPushButton#primary:hover {
    background-color: #00b8e6;
}

QPushButton#danger {
    background-color: #e94560;
    color: white;
    border: none;
}

QPushButton#danger:hover {
    background-color: #d63850;
}

QPushButton#success {
    background-color: #00c853;
    color: white;
    border: none;
}

QPushButton#success:hover {
    background-color: #00b248;
}

QComboBox {
    background-color: #16213e;
    color: #eaeaea;
    border: 1px solid #0f3460;
    border-radius: 6px;
    padding: 6px 12px;
    min-width: 150px;
}

QComboBox:hover {
    border-color: #00d4ff;
}

QComboBox::drop-down {
    border: none;
    width: 30px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid #00d4ff;
    margin-right: 10px;
}

QComboBox QAbstractItemView {
    background-color: #16213e;
    color: #eaeaea;
    selection-background-color: #0f3460;
    border: 1px solid #0f3460;
}

QSlider::groove:horizontal {
    height: 6px;
    background-color: #0f3460;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    width: 18px;
    height: 18px;
    margin: -6px 0;
    background-color: #00d4ff;
    border-radius: 9px;
}

QSlider::handle:horizontal:hover {
    background-color: #00b8e6;
}

QSlider::sub-page:horizontal {
    background-color: #00d4ff;
    border-radius: 3px;
}

QProgressBar {
    background-color: #0f3460;
    border-radius: 4px;
    text-align: center;
    color: white;
}

QProgressBar::chunk {
    background-color: #00d4ff;
    border-radius: 4px;
}

QGroupBox {
    background-color: #16213e;
    border: 1px solid #0f3460;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 12px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 4px 12px;
    color: #00d4ff;
    font-weight: bold;
}

QScrollArea {
    background-color: transparent;
    border: none;
}

QScrollBar:vertical {
    background-color: #1a1a2e;
    width: 10px;
    border-radius: 5px;
}

QScrollBar::handle:vertical {
    background-color: #0f3460;
    border-radius: 5px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background-color: #00d4ff;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QCheckBox {
    spacing: 8px;
}

QCheckBox::indicator {
    width: 20px;
    height: 20px;
    border-radius: 4px;
    border: 2px solid #0f3460;
    background-color: #16213e;
}

QCheckBox::indicator:checked {
    background-color: #00d4ff;
    border-color: #00d4ff;
}

QLineEdit {
    background-color: #16213e;
    color: #eaeaea;
    border: 1px solid #0f3460;
    border-radius: 6px;
    padding: 8px 12px;
}

QLineEdit:focus {
    border-color: #00d4ff;
}

QSpinBox, QDoubleSpinBox {
    background-color: #16213e;
    color: #eaeaea;
    border: 1px solid #0f3460;
    border-radius: 6px;
    padding: 4px 8px;
}

QTabWidget::pane {
    border: 1px solid #0f3460;
    border-radius: 8px;
    background-color: #16213e;
}

QTabBar::tab {
    background-color: #1a1a2e;
    color: #888;
    padding: 10px 20px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
}

QTabBar::tab:selected {
    background-color: #16213e;
    color: #00d4ff;
}

QTabBar::tab:hover {
    color: #eaeaea;
}

QListWidget {
    background-color: #16213e;
    border: 1px solid #0f3460;
    border-radius: 8px;
    padding: 4px;
}

QListWidget::item {
    padding: 8px;
    border-radius: 4px;
}

QListWidget::item:selected {
    background-color: #0f3460;
    color: #00d4ff;
}

QListWidget::item:hover {
    background-color: #1a2744;
}
"""


LEVEL_METER_STYLE = """
QProgressBar {
    background-color: #0f3460;
    border-radius: 3px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #00c853,
        stop: 0.7 #ffeb3b,
        stop: 1.0 #e94560
    );
    border-radius: 3px;
}
"""


EFFECT_CARD_STYLE = """
QFrame#effectCard {
    background-color: #16213e;
    border: 1px solid #0f3460;
    border-radius: 8px;
}

QFrame#effectCard:hover {
    border-color: #00d4ff;
}

QFrame#effectCardSelected {
    background-color: #1a2744;
    border: 2px solid #00d4ff;
    border-radius: 8px;
}
"""
