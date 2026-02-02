"""
VOILA Effects Panel
Effects chain management with drag-drop and parameter editing.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame, QSlider, QCheckBox, QComboBox,
    QSpinBox, QDoubleSpinBox, QGroupBox, QDialog, QGridLayout,
    QListWidget, QListWidgetItem
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from .styles import EFFECT_CARD_STYLE


class EffectCard(QFrame):
    """Single effect card in the chain."""

    selected = pyqtSignal(int)
    removed = pyqtSignal(int)
    toggled = pyqtSignal(int, bool)

    def __init__(self, index: int, effect_data: dict, parent=None):
        super().__init__(parent)
        self.index = index
        self.effect_data = effect_data
        self._setup_ui()

    def _setup_ui(self):
        self.setObjectName("effectCard")
        self.setStyleSheet(EFFECT_CARD_STYLE)
        self.setFixedHeight(60)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)

        # Enable checkbox
        self.enable_cb = QCheckBox()
        self.enable_cb.setChecked(self.effect_data.get('enabled', True))
        self.enable_cb.stateChanged.connect(self._on_toggle)
        layout.addWidget(self.enable_cb)

        # Effect name
        name = QLabel(self.effect_data.get('name', 'Effect'))
        name.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        layout.addWidget(name)

        # Effect type
        type_label = QLabel(self.effect_data.get('type', ''))
        type_label.setStyleSheet("color: #888; font-size: 10px;")
        layout.addWidget(type_label)

        layout.addStretch()

        # Remove button
        remove_btn = QPushButton("X")
        remove_btn.setFixedSize(24, 24)
        remove_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #888;
                border: none;
                font-weight: bold;
            }
            QPushButton:hover {
                color: #e94560;
            }
        """)
        remove_btn.clicked.connect(lambda: self.removed.emit(self.index))
        layout.addWidget(remove_btn)

    def mousePressEvent(self, event):
        self.selected.emit(self.index)
        super().mousePressEvent(event)

    def set_selected(self, selected: bool):
        self.setObjectName("effectCardSelected" if selected else "effectCard")
        self.setStyleSheet(EFFECT_CARD_STYLE)

    def _on_toggle(self, state):
        self.toggled.emit(self.index, state == Qt.CheckState.Checked.value)


class AddEffectDialog(QDialog):
    """Dialog to add a new effect."""

    def __init__(self, effect_types: list, parent=None):
        super().__init__(parent)
        self.effect_types = effect_types
        self.selected_type = None
        self._setup_ui()

    def _setup_ui(self):
        self.setWindowTitle("Add Effect")
        self.setFixedSize(400, 500)

        layout = QVBoxLayout(self)

        # Title
        title = QLabel("Select Effect Type")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #00d4ff;")
        layout.addWidget(title)

        # Effect list
        self.effect_list = QListWidget()
        self.effect_list.itemDoubleClicked.connect(self._on_select)

        for effect in self.effect_types:
            item = QListWidgetItem(f"{effect['name']}")
            item.setData(Qt.ItemDataRole.UserRole, effect['type'])
            item.setToolTip(effect.get('description', ''))
            self.effect_list.addItem(item)

        layout.addWidget(self.effect_list)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        add_btn = QPushButton("Add")
        add_btn.setObjectName("primary")
        add_btn.clicked.connect(self._on_add)
        btn_layout.addWidget(add_btn)

        layout.addLayout(btn_layout)

    def _on_select(self, item):
        self.selected_type = item.data(Qt.ItemDataRole.UserRole)
        self.accept()

    def _on_add(self):
        item = self.effect_list.currentItem()
        if item:
            self.selected_type = item.data(Qt.ItemDataRole.UserRole)
            self.accept()


class ParameterEditor(QWidget):
    """Effect parameter editor."""

    param_changed = pyqtSignal(str, object)

    def __init__(self, effect_data: dict, param_info: dict, parent=None):
        super().__init__(parent)
        self.effect_data = effect_data
        self.param_info = param_info
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        # Effect title
        title = QLabel(self.effect_data.get('name', 'Effect'))
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #00d4ff;")
        layout.addWidget(title)

        params = self.effect_data.get('params', {})

        for param_name, value in params.items():
            info = self.param_info.get(param_name, {})
            self._add_param_control(layout, param_name, value, info)

        layout.addStretch()

    def _add_param_control(self, layout, name: str, value, info: dict):
        """Add a parameter control widget."""
        row = QHBoxLayout()

        # Label
        label_text = info.get('label', name.replace('_', ' ').title())
        unit = info.get('unit', '')
        if unit:
            label_text += f" ({unit})"

        label = QLabel(label_text)
        label.setMinimumWidth(120)
        row.addWidget(label)

        # Control based on type
        if 'options' in info:
            # Dropdown
            combo = QComboBox()
            for opt in info['options']:
                combo.addItem(str(opt))
            if isinstance(value, int):
                combo.setCurrentIndex(value)
            else:
                combo.setCurrentText(str(value))
            combo.currentTextChanged.connect(
                lambda v, n=name: self.param_changed.emit(n, v)
            )
            row.addWidget(combo)

        elif isinstance(value, bool):
            # Checkbox
            cb = QCheckBox()
            cb.setChecked(value)
            cb.stateChanged.connect(
                lambda s, n=name: self.param_changed.emit(n, s == Qt.CheckState.Checked.value)
            )
            row.addWidget(cb)

        elif isinstance(value, int):
            # Integer slider
            min_val = info.get('min', 0)
            max_val = info.get('max', 100)

            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setMinimum(int(min_val))
            slider.setMaximum(int(max_val))
            slider.setValue(value)

            val_label = QLabel(str(value))
            val_label.setMinimumWidth(40)

            def on_int_change(v, n=name, lbl=val_label):
                lbl.setText(str(v))
                self.param_changed.emit(n, v)

            slider.valueChanged.connect(on_int_change)
            row.addWidget(slider)
            row.addWidget(val_label)

        elif isinstance(value, float):
            # Float slider
            min_val = info.get('min', 0.0)
            max_val = info.get('max', 1.0)

            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setMinimum(0)
            slider.setMaximum(100)
            slider.setValue(int((value - min_val) / (max_val - min_val) * 100))

            val_label = QLabel(f"{value:.2f}")
            val_label.setMinimumWidth(40)

            def on_float_change(v, n=name, lbl=val_label, mn=min_val, mx=max_val):
                actual = mn + (v / 100.0) * (mx - mn)
                lbl.setText(f"{actual:.2f}")
                self.param_changed.emit(n, actual)

            slider.valueChanged.connect(on_float_change)
            row.addWidget(slider)
            row.addWidget(val_label)

        elif isinstance(value, list):
            # List input (for intervals)
            text = QLabel(str(value))
            row.addWidget(text)

        layout.addLayout(row)


class EffectsPanel(QWidget):
    """Effects chain panel."""

    effect_added = pyqtSignal(str)
    effect_removed = pyqtSignal(int)
    effect_selected = pyqtSignal(int)
    effect_toggled = pyqtSignal(int, bool)
    effect_param_changed = pyqtSignal(int, str, object)

    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.selected_index = -1
        self._setup_ui()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setSpacing(16)

        # Left side - effects chain
        chain_panel = QWidget()
        chain_layout = QVBoxLayout(chain_panel)
        chain_layout.setContentsMargins(0, 0, 0, 0)

        # Header
        header = QHBoxLayout()
        title = QLabel("Effects Chain")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #00d4ff;")
        header.addWidget(title)

        add_btn = QPushButton("+ Add Effect")
        add_btn.setObjectName("primary")
        add_btn.clicked.connect(self._on_add_effect)
        header.addWidget(add_btn)

        chain_layout.addLayout(header)

        # Effects list scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.chain_container = QWidget()
        self.chain_layout = QVBoxLayout(self.chain_container)
        self.chain_layout.setSpacing(8)
        self.chain_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        scroll.setWidget(self.chain_container)
        chain_layout.addWidget(scroll)

        layout.addWidget(chain_panel, stretch=1)

        # Right side - parameter editor
        self.params_panel = QWidget()
        self.params_layout = QVBoxLayout(self.params_panel)
        self.params_layout.setContentsMargins(0, 0, 0, 0)

        params_title = QLabel("Effect Parameters")
        params_title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        params_title.setStyleSheet("color: #00d4ff;")
        self.params_layout.addWidget(params_title)

        self.params_placeholder = QLabel("Select an effect to edit its parameters")
        self.params_placeholder.setStyleSheet("color: #888;")
        self.params_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.params_layout.addWidget(self.params_placeholder)

        self.params_layout.addStretch()
        layout.addWidget(self.params_panel, stretch=1)

    def refresh(self):
        """Refresh the effects chain display."""
        # Clear existing cards
        while self.chain_layout.count():
            item = self.chain_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Add cards for each effect
        effects = self.engine.get_effects()
        for i, effect_data in enumerate(effects):
            card = EffectCard(i, effect_data)
            card.selected.connect(self._on_effect_selected)
            card.removed.connect(self._on_effect_removed)
            card.toggled.connect(self._on_effect_toggled)

            if i == self.selected_index:
                card.set_selected(True)

            self.chain_layout.addWidget(card)

        # Empty state
        if not effects:
            empty = QLabel("No effects added.\nClick '+ Add Effect' to start.")
            empty.setStyleSheet("color: #888;")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.chain_layout.addWidget(empty)

    def _on_add_effect(self):
        """Show add effect dialog."""
        dialog = AddEffectDialog(self.engine.get_effect_types(), self)
        if dialog.exec() and dialog.selected_type:
            self.effect_added.emit(dialog.selected_type)

    def _on_effect_selected(self, index: int):
        """Handle effect selection."""
        self.selected_index = index
        self.refresh()
        self._show_params(index)
        self.effect_selected.emit(index)

    def _on_effect_removed(self, index: int):
        """Handle effect removal."""
        if self.selected_index == index:
            self.selected_index = -1
            self._clear_params()
        elif self.selected_index > index:
            self.selected_index -= 1

        self.effect_removed.emit(index)

    def _on_effect_toggled(self, index: int, enabled: bool):
        """Handle effect enable/disable."""
        self.effect_toggled.emit(index, enabled)

    def _show_params(self, index: int):
        """Show parameter editor for effect."""
        self._clear_params()

        effect = self.engine.get_effect(index)
        if not effect:
            return

        editor = ParameterEditor(effect.to_dict(), effect.get_param_info())
        editor.param_changed.connect(
            lambda name, val, idx=index: self.effect_param_changed.emit(idx, name, val)
        )

        # Insert after title
        self.params_layout.insertWidget(1, editor)

    def _clear_params(self):
        """Clear parameter editor."""
        # Remove all widgets except title and stretch
        while self.params_layout.count() > 2:
            item = self.params_layout.takeAt(1)
            if item.widget():
                item.widget().deleteLater()

        # Re-add placeholder if needed
        if self.params_layout.count() == 2:
            self.params_placeholder = QLabel("Select an effect to edit its parameters")
            self.params_placeholder.setStyleSheet("color: #888;")
            self.params_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.params_layout.insertWidget(1, self.params_placeholder)
