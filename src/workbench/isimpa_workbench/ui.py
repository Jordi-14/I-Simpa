"""Native Qt6 integration candidate for the four-workspace application.

All editing delegates to ProjectDocument. Historical views and exports consume
one ResultQueryController. Calculation states come from the real supervisor;
the shell never infers success from a progress animation or a return message.
"""
from __future__ import annotations

from dataclasses import replace
import math
from pathlib import Path
import re
import sys
from typing import Any, Callable
from types import SimpleNamespace

from PySide6.QtCore import (
    QAbstractTableModel, QEvent, QModelIndex, QObject, QPointF, QRunnable, QSettings,
    QSignalBlocker, QSize, Qt, QTemporaryDir, QThreadPool, QTimer, Signal,
)
from PySide6.QtGui import QAction, QActionGroup, QColor, QFont, QKeySequence, QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QDialog, QDialogButtonBox,
    QDockWidget, QFileDialog, QFormLayout, QFrame, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QListWidget, QMainWindow, QMessageBox, QPlainTextEdit,
    QProgressBar, QPushButton, QScrollArea, QSizePolicy, QSplitter, QStackedWidget,
    QTabBar, QTableView, QTableWidget, QTableWidgetItem, QToolBar, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget,
)

from .contracts import (
    EntityKind, JobState, ResultDataset, ResultQuery, ResultQueryController,
    TERMINAL_STATES, ValueState, shared_value,
)
from .viewport import SceneViewport


_BASE_FONT: QFont | None = None

_KIND_LABELS = (
    (EntityKind.SURFACE, "Surface groups"), (EntityKind.MATERIAL, "Materials"),
    (EntityKind.SOURCE, "Sound sources"), (EntityKind.POINT_RECEIVER, "Point receivers"),
    (EntityKind.SURFACE_RECEIVER, "Surface receivers"),
    (EntityKind.FITTING_ZONE, "Fitting zones"), (EntityKind.VOLUME, "Volumes"),
    (EntityKind.METHOD, "Calculation methods"), (EntityKind.OTHER, "Other project objects"),
)


def _heading(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("sectionHeading")
    return label


def _wrap(text: str = "") -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


def _panel(layout: Any) -> QWidget:
    widget = QWidget()
    widget.setLayout(layout)
    return widget


class _TaskSignals(QObject):
    finished = Signal(object)
    failed = Signal(str)


class _Task(QRunnable):
    def __init__(self, operation: Callable[[], Any]) -> None:
        super().__init__()
        self.operation = operation
        self.signals = _TaskSignals()

    def run(self) -> None:
        try:
            result = self.operation()
        except Exception as exc:
            self.signals.failed.emit(str(exc))
        else:
            self.signals.finished.emit(result)


class _SemanticSummary(QPlainTextEdit):
    """Scrollable metadata remains reachable when text size increases."""
    def __init__(self) -> None:
        super().__init__()
        self.setReadOnly(True)
        self.setTabChangesFocus(True)
        self.setObjectName("resultSemantics")
        self.setAccessibleName("Result units, validity and provenance")

    def setText(self, text: str) -> None:
        self.setPlainText(text)


class DatasetTableModel(QAbstractTableModel):
    """Exact raw values for the current controller dataset, without formatting loss."""
    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.dataset: ResultDataset | None = None
        self.columns: tuple = ()

    def set_dataset(self, dataset: ResultDataset | None, columns: tuple = ()) -> None:
        self.beginResetModel()
        self.dataset = dataset
        self.columns = columns or (dataset.columns if dataset else ())
        self.endResetModel()

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else max((len(c.values) for c in self.columns), default=0)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.columns)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or role not in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole):
            return None
        values = self.columns[index.column()].values
        value = values[index.row()] if index.row() < len(values) else None
        if value is None or (isinstance(value, float) and not math.isfinite(value)):
            return "Unavailable"
        return repr(value) if isinstance(value, (float, int)) else str(value)

    def headerData(self, section: int, orientation: Qt.Orientation,
                   role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if role not in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole):
            return None
        if orientation == Qt.Orientation.Vertical:
            return str(section+1)
        if section >= len(self.columns):
            return None
        column = self.columns[section]
        unit = column.quantity.unit if column.quantity else ""
        return f"{column.label} [{unit}]" if unit and unit != "unknown" else column.label


class CurvePlot(QWidget):
    """Raw numeric columns against their underlying row order; no derived metrics."""
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.columns: tuple = ()
        self.setMinimumHeight(170)
        self.setAccessibleName("Raw result response plot")

    def set_columns(self, columns: tuple) -> None:
        self.columns = columns
        self.update()

    def paintEvent(self, _event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), self.palette().color(QPalette.ColorRole.Base))
        numeric = [(column, [(i, value) for i, value in enumerate(column.values)
                             if isinstance(value, (int, float)) and math.isfinite(value)])
                   for column in self.columns]
        numeric = [(column, points) for column, points in numeric if points]
        if not numeric:
            painter.setPen(self.palette().color(QPalette.ColorRole.PlaceholderText))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Select an actual numerical dataset to view its response.")
            return
        units = {column.quantity.unit if column.quantity else "unknown" for column, _points in numeric}
        if len(units) > 1 or (len(numeric) > 1 and "unknown" in units):
            painter.setPen(self.palette().color(QPalette.ColorRole.PlaceholderText))
            painter.drawText(self.rect().adjusted(25, 25, -25, -25),
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                             "Select one numerical quantity to plot.\n"
                             "Different or unknown units are not combined on one axis.")
            return
        left, top, right, bottom = 65, 34, self.width()-20, self.height()-47
        all_values = [value for _column, points in numeric for _i, value in points]
        low, high = min(all_values), max(all_values)
        if low == high:
            low, high = low-0.5, high+0.5
        count = max(len(column.values) for column, _points in numeric)
        painter.setPen(QPen(self.palette().color(QPalette.ColorRole.Mid), 1))
        painter.drawLine(left, bottom, right, bottom)
        painter.drawLine(left, top, left, bottom)
        painter.setPen(self.palette().color(QPalette.ColorRole.Text))
        painter.drawText(5, top+4, format(high, ".5g"))
        painter.drawText(5, bottom+4, format(low, ".5g"))
        painter.drawText(left, self.height()-12, "Sample index · underlying row order")
        painter.drawText(right-45, bottom+17, str(max(count-1, 0)))
        dark = self.palette().color(QPalette.ColorRole.Base).lightness() < 128
        colors = (("#7ab8ff", "#71cfb7", "#e9ba83", "#be9ce9", "#e99bbb", "#85c5cd") if dark
                  else ("#236ac0", "#228677", "#aa6b3c", "#7e5eaf", "#a65272", "#44747b"))
        for number, (column, points) in enumerate(numeric[:12]):
            painter.setPen(QPen(QColor(colors[number % len(colors)]), 1.7))
            path = QPainterPath()
            last = None
            # Gaps remain gaps; table/export retain every underlying value.
            stride = max(1, len(points)//20000)
            for index, value in points[::stride]:
                point = QPointF(left + (right-left)*index/max(count-1, 1),
                                bottom - (bottom-top)*(value-low)/(high-low))
                if last is None or index-last > stride:
                    path.moveTo(point)
                else:
                    path.lineTo(point)
                last = index
            painter.drawPath(path)
            if len(points) == 1:
                i, value = points[0]
                painter.drawEllipse(QPointF(left+(right-left)*i/max(count-1, 1),
                                            bottom-(bottom-top)*(value-low)/(high-low)), 3, 3)
            painter.drawText(left + (number % 3)*max(130, (right-left)//3),
                             16 + (number//3)*13, column.label[:28])


class ReceiverMap(QWidget):
    receiver_selected = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.entries: tuple = ()
        self.receiver_id: str | None = None
        self._points: list[tuple[str, QPointF]] = []
        self.setMinimumSize(220, 170)
        self.setAccessibleName("Archived point receiver locations, XY projection")

    def paintEvent(self, _event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), self.palette().color(QPalette.ColorRole.AlternateBase))
        unique = {entry.receiver_id: entry for entry in self.entries
                  if entry.receiver_id and entry.position is not None}
        self._points = []
        painter.setPen(self.palette().color(QPalette.ColorRole.Text))
        painter.drawText(12, 23, "Archived receiver positions · XY")
        if not unique:
            painter.drawText(self.rect().adjusted(20, 35, -20, -15),
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                             "Receiver coordinates are unavailable in this dataset.\n"
                             "Unknown positions are not inferred from the current project.")
            return
        xs, ys = [entry.position[0] for entry in unique.values()], [entry.position[1] for entry in unique.values()]
        lo_x, hi_x, lo_y, hi_y = min(xs), max(xs), min(ys), max(ys)
        span = max(hi_x-lo_x, hi_y-lo_y, 1.0)
        scale = min(self.width()-70, self.height()-85)/span
        for entity_id, entry in unique.items():
            point = QPointF(self.width()/2+(entry.position[0]-(lo_x+hi_x)/2)*scale,
                            self.height()/2-(entry.position[1]-(lo_y+hi_y)/2)*scale)
            self._points.append((entity_id, point))
            selected = entity_id == self.receiver_id
            painter.setPen(QPen(QColor("#174f93" if selected else "#5f879b"), 2 if selected else 1))
            painter.setBrush(QColor("#3986d6" if selected else "#9cbcc9"))
            painter.drawEllipse(point, 6 if selected else 4, 6 if selected else 4)
        painter.setPen(self.palette().color(QPalette.ColorRole.Text))
        painter.drawText(12, self.height()-13,
                         f"X {lo_x:g}–{hi_x:g} m   Y {lo_y:g}–{hi_y:g} m")

    def mousePressEvent(self, event: Any) -> None:
        if self._points:
            receiver, point = min(self._points, key=lambda item:
                                  (item[1].x()-event.position().x())**2+
                                  (item[1].y()-event.position().y())**2)
            if (point-event.position()).manhattanLength() <= 18:
                self.receiver_selected.emit(receiver)
        event.accept()


class MainWindow(QMainWindow):
    document_changed = Signal(object)

    def __init__(self, document: Any = None, supervisor: Any = None,
                 query_controller: ResultQueryController | None = None,
                 parent: QWidget | None = None, *, settings: QSettings | None = None) -> None:
        super().__init__(parent)
        global _BASE_FONT
        if _BASE_FONT is None:
            _BASE_FONT = QFont(QApplication.font())
        self.setObjectName("isimpaWorkbench")
        self.resize(1380, 900)
        self.setMinimumSize(920, 620)
        self.document = None
        self.supervisor = supervisor
        self.result_query = query_controller or ResultQueryController()
        self.catalog: Any = None
        self._catalog_generation = 0
        self._runs_to_index: list[Any] = []
        self._subscriptions: list[Callable] = []
        self._tasks: set[_Task] = set()
        self._temporary = QTemporaryDir()
        self._preparing = False
        self._refreshing = False
        self._active_run_id: str | None = None
        self._snapshots: dict[str, Any] = {}
        self._job_states: dict[str, JobState] = {}
        self._result_items: dict[str, QTreeWidgetItem] = {}
        self._entity_items: dict[str, QTreeWidgetItem] = {}
        self._inspector_keys: dict[int, Any] = {}
        self._settings = settings if settings is not None else QSettings("I-Simpa", "WorkbenchCandidate")
        self.theme = str(self._settings.value("appearance/theme", "system"))
        if self.theme not in ("system", "light", "dark"):
            self.theme = "system"
        self.density = str(self._settings.value("appearance/density", "comfortable"))
        if self.density not in ("comfortable", "compact"):
            self.density = "comfortable"
        try:
            self.text_scale = float(self._settings.value("appearance/text_scale", 1.0))
        except (TypeError, ValueError):
            self.text_scale = 1.0
        if self.text_scale not in (0.9, 1.0, 1.25, 1.5):
            self.text_scale = 1.0
        self._build_actions()
        self._build_shell()
        for combo in self.findChildren(QComboBox):
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumContentsLength(16)
        self._apply_appearance()
        self.result_query.changed.subscribe(self._query_changed)
        self.result_query.loaded.subscribe(self._display_dataset)
        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(100)
        self._poll_timer.timeout.connect(self._poll_jobs)
        self._poll_timer.start()
        self._recovery_timer = QTimer(self)
        self._recovery_timer.setInterval(60000)
        self._recovery_timer.timeout.connect(self._autosave_recovery)
        self._recovery_timer.start()
        self.set_document(document)

    def _action(self, text: str, callback: Callable, shortcut: Any = None) -> QAction:
        action = QAction(text, self)
        action.triggered.connect(callback)
        if shortcut is not None:
            action.setShortcut(shortcut)
        return action

    def _build_actions(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        self.open_action = self._action("&Open project…", self._choose_project, QKeySequence.StandardKey.Open)
        self.save_action = self._action("Save upgraded &copy…", self._choose_save, QKeySequence.StandardKey.SaveAs)
        self.recovery_action = self._action("Write &recovery copy…", self._choose_recovery)
        self.open_recovery_action = self._action("Open recovery copy…", self._choose_project)
        file_menu.addActions([self.open_action, self.save_action, self.recovery_action, self.open_recovery_action])
        file_menu.addSeparator()
        file_menu.addAction(self._action("Open numerical result…", self._choose_result))
        file_menu.addSeparator()
        file_menu.addAction(self._action("Close", self.close, QKeySequence.StandardKey.Close))
        edit_menu = self.menuBar().addMenu("&Edit")
        self.undo_action = self._action("Undo", self._undo, QKeySequence.StandardKey.Undo)
        self.redo_action = self._action("Redo", self._redo, QKeySequence.StandardKey.Redo)
        edit_menu.addActions([self.undo_action, self.redo_action])
        self.find_action = self._action("Find objects or datasets", self._focus_search, QKeySequence.StandardKey.Find)
        edit_menu.addAction(self.find_action)
        self.view_menu = self.menuBar().addMenu("&View")
        self.frame_all_action = self._action("Frame all", lambda: self.viewport.frame_all(), "Shift+F")
        self.frame_selection_action = self._action("Frame selection", lambda: self.viewport.frame_selection(), "F")
        for action in (self.frame_all_action, self.frame_selection_action):
            action.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
            self.view_menu.addAction(action)
        for name in ("Isometric", "Top", "Front", "Right"):
            self.view_menu.addAction(self._action(name, lambda checked=False, n=name: self.viewport.set_view(n)))
        self.orthographic_action = self._action("Orthographic projection", lambda checked: self.viewport.set_orthographic(checked))
        self.orthographic_action.setCheckable(True)
        self.orthographic_action.setChecked(True)
        self.view_menu.addAction(self.orthographic_action)
        self.wireframe_action = self._action("Wireframe", lambda checked: self.viewport.set_wireframe(checked))
        self.wireframe_action.setCheckable(True)
        self.view_menu.addAction(self.wireframe_action)
        self.view_menu.addSeparator()
        appearance = self.view_menu.addMenu("Appearance")
        self.theme_actions = {}
        group = QActionGroup(self)
        group.setExclusive(True)
        for mode, label in (("system", "Follow system theme"), ("light", "Light"), ("dark", "Dark")):
            action = self._action(label, lambda checked=False, value=mode: self.set_theme(value))
            action.setCheckable(True)
            group.addAction(action)
            appearance.addAction(action)
            self.theme_actions[mode] = action
        appearance.addSeparator()
        self.density_actions = {}
        group = QActionGroup(self)
        group.setExclusive(True)
        for mode in ("comfortable", "compact"):
            action = self._action(mode.capitalize()+" density", lambda checked=False, value=mode: self.set_density(value))
            action.setCheckable(True)
            group.addAction(action)
            appearance.addAction(action)
            self.density_actions[mode] = action
        text_menu = appearance.addMenu("Text size")
        self.scale_actions = {}
        group = QActionGroup(self)
        group.setExclusive(True)
        for scale in (0.9, 1.0, 1.25, 1.5):
            action = self._action(f"{round(scale*100)}%", lambda checked=False, value=scale: self.set_text_scale(value))
            action.setCheckable(True)
            group.addAction(action)
            text_menu.addAction(action)
            self.scale_actions[scale] = action
        self.view_menu.addSeparator()
        workspace_menu = self.menuBar().addMenu("&Workspace")
        self.workspace_actions = []
        for index, name in enumerate(("Model", "Simulate", "Results", "Compare")):
            action = self._action(name, lambda checked=False, i=index: self.workspaces.setCurrentIndex(i), f"Ctrl+{index+1}")
            workspace_menu.addAction(action)
            self.workspace_actions.append(action)
        study_menu = self.menuBar().addMenu("&Study")
        self.run_action = self._action("Capture inputs and queue run", self.queue_run)
        study_menu.addAction(self.run_action)
        study_menu.addAction(self._action("Export current numerical data…", self._choose_export))
        help_menu = self.menuBar().addMenu("&Help")
        help_menu.addAction(self._action("Keyboard and prototype scope", self._show_help))
        self.region_action = self._action("Next region", self._next_region, "F6")
        self.addAction(self.region_action)
        self.save_shortcut = self._action("Save copy", self._choose_save, QKeySequence.StandardKey.Save)
        self.addAction(self.save_shortcut)

    def _build_shell(self) -> None:
        toolbar = QToolBar("Project", self)
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(18, 18))
        toolbar.addActions([self.open_action, self.save_action])
        toolbar.addSeparator()
        toolbar.addActions([self.undo_action, self.redo_action])
        self.addToolBar(toolbar)
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(18, 9, 18, 14)
        layout.setSpacing(12)
        self.workspaces = QTabBar()
        self.workspaces.setObjectName("workspaceTabs")
        self.workspaces.setAccessibleName("Workspace")
        self.workspaces.setExpanding(False)
        self.workspaces.setDrawBase(False)
        for name in ("Model", "Simulate", "Results", "Compare"):
            self.workspaces.addTab(name)
        layout.addWidget(self.workspaces)
        self.context_edit = QLabel()
        self.context_edit.setObjectName("projectContext")
        self.context_edit.setWordWrap(True)
        self.context_view = QLabel("Viewing: no historical run selected")
        self.context_view.setObjectName("secondaryContext")
        self.context_view.setWordWrap(True)
        context = QHBoxLayout()
        labels = QVBoxLayout()
        labels.addWidget(self.context_edit)
        labels.addWidget(self.context_view)
        context.addLayout(labels, 1)
        self.active_job_label = QLabel("No active calculation")
        self.active_job_label.setObjectName("jobContext")
        self.active_job_label.setWordWrap(True)
        self.active_job_label.setMaximumWidth(230)
        context.addWidget(self.active_job_label)
        layout.addLayout(context)
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(divider)
        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_model_page())
        self.pages.addWidget(self._build_simulate_page())
        self.pages.addWidget(self._build_results_page())
        self.pages.addWidget(self._build_compare_page())
        layout.addWidget(self.pages, 1)
        self.setCentralWidget(central)
        self._build_outliner()
        self._build_inspector()
        self._build_activity()
        self.workspaces.currentChanged.connect(self._workspace_changed)
        self.statusBar().showMessage("Open a project to begin. Imported originals are protected.")

    def _build_model_page(self) -> QWidget:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        tools = QHBoxLayout()
        tools.addWidget(QLabel("Select surface groups"))
        tools.addStretch()
        for text, callback in (("Frame all", lambda: self.viewport.frame_all()),
                               ("Frame selection", lambda: self.viewport.frame_selection())):
            button = QPushButton(text)
            button.clicked.connect(callback)
            tools.addWidget(button)
        layout.addLayout(tools)
        self.viewport = SceneViewport()
        self.viewport.addActions([self.frame_all_action, self.frame_selection_action])
        self.viewport.selection_requested.connect(self._viewport_selection)
        layout.addWidget(self.viewport, 1)
        self.model_scope = _wrap("Select a surface group to inspect its properties or assign a material. Shift extends selection.")
        self.model_scope.setObjectName("mutedText")
        layout.addWidget(self.model_scope)
        return _panel(layout)

    def _build_simulate_page(self) -> QWidget:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(_heading("Configure an existing calculation"))
        layout.addWidget(_wrap("The run captures project inputs and engine identity before entering the serial queue. Editing becomes available after capture."))
        form = QFormLayout()
        form.setVerticalSpacing(13)
        self.method_combo = QComboBox()
        self.method_combo.addItem("Classical theory of reverberation (TCR)", "ctr")
        self.method_combo.addItem("SPPS particle tracing", "spps")
        self.method_combo.currentIndexChanged.connect(self._method_changed)
        form.addRow("Method", self.method_combo)
        self.study_summary = _wrap("No editable project")
        form.addRow("Model context", self.study_summary)
        self.engine_path = QLineEdit()
        self.engine_path.setAccessibleName("Calculation engine executable")
        self.engine_path.setPlaceholderText("Select the actual calculation executable")
        engine_row = QHBoxLayout()
        engine_row.addWidget(self.engine_path)
        browse = QPushButton("Choose…")
        browse.clicked.connect(lambda: self._choose_file_into(self.engine_path, "Choose calculation executable"))
        engine_row.addWidget(browse)
        form.addRow("Engine executable", _panel(engine_row))
        self.mesher_path = QLineEdit()
        self.mesher_path.setAccessibleName("Optional TetGen mesher executable")
        self.mesher_path.setPlaceholderText("Optional; required when frozen geometry needs remeshing")
        mesh_row = QHBoxLayout()
        mesh_row.addWidget(self.mesher_path)
        browse_mesh = QPushButton("Choose…")
        browse_mesh.clicked.connect(lambda: self._choose_file_into(self.mesher_path, "Choose TetGen executable"))
        mesh_row.addWidget(browse_mesh)
        form.addRow("TetGen executable", _panel(mesh_row))
        self.run_storage = QLineEdit()
        self.run_storage.setAccessibleName("Run storage directory")
        storage_row = QHBoxLayout()
        storage_row.addWidget(self.run_storage)
        browse_storage = QPushButton("Choose…")
        browse_storage.clicked.connect(self._choose_storage)
        storage_row.addWidget(browse_storage)
        form.addRow("Run storage", _panel(storage_row))
        layout.addLayout(form)
        self.preflight_label = _wrap("Unsupported changes or unavailable assets stop preparation with an actionable error. Calculation settings remain in the authoritative project inspector.")
        self.preflight_label.setObjectName("mutedText")
        layout.addWidget(self.preflight_label)
        controls = QHBoxLayout()
        self.queue_button = QPushButton("Capture inputs and queue run")
        self.queue_button.setObjectName("primaryButton")
        self.queue_button.clicked.connect(self.queue_run)
        self.cancel_button = QPushButton("Cancel active run")
        self.cancel_button.clicked.connect(self.cancel_run)
        self.cancel_button.setEnabled(False)
        controls.addWidget(self.queue_button)
        controls.addWidget(self.cancel_button)
        controls.addStretch()
        layout.addLayout(controls)
        self.job_progress = QProgressBar()
        self.job_progress.setRange(0, 1)
        self.job_progress.setValue(0)
        self.job_progress.setTextVisible(False)
        self.job_progress.setAccessibleName("Observed calculation progress")
        layout.addWidget(self.job_progress)
        self.run_status = _wrap("No run started. A successful process exit and valid expected outputs are required for success.")
        layout.addWidget(self.run_status)
        layout.addStretch()
        content = _panel(layout)
        scroll = QScrollArea()
        scroll.setObjectName("simulationScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)
        return scroll

    def _build_results_page(self) -> QWidget:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        query = QHBoxLayout()
        query.addWidget(QLabel("Numerical columns"))
        self.result_column_combo = QComboBox()
        self.result_column_combo.setMinimumWidth(210)
        self.result_column_combo.setAccessibleName("Result quantity and band")
        self.result_column_combo.addItem("All columns", None)
        self.result_column_combo.activated.connect(self._result_column_changed)
        query.addWidget(self.result_column_combo, 1)
        self.export_button = QPushButton("Export numerical data…")
        self.export_button.clicked.connect(self._choose_export)
        self.export_button.setEnabled(False)
        query.addWidget(self.export_button)
        layout.addLayout(query)
        self.result_semantics = _SemanticSummary()
        self.result_semantics.setText("Choose an archived dataset in the result catalog or open a GABE output. Missing provenance remains unknown.")
        layout.addWidget(self.result_semantics)
        upper = QSplitter(Qt.Orientation.Horizontal)
        self.receiver_map = ReceiverMap()
        self.receiver_map.receiver_selected.connect(self._map_receiver_selected)
        self.curve_plot = CurvePlot()
        upper.addWidget(self.receiver_map)
        upper.addWidget(self.curve_plot)
        upper.setSizes([300, 600])
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(upper)
        self.result_table_model = DatasetTableModel(self)
        self.result_table = QTableView()
        self.result_table.setObjectName("numericalResultTable")
        self.result_table.setAccessibleName("Exact numerical result samples")
        self.result_table.setModel(self.result_table_model)
        self.result_table.setAlternatingRowColors(True)
        self.result_table.setMinimumHeight(125)
        self.result_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.result_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.result_table.horizontalHeader().setDefaultSectionSize(150)
        split.addWidget(self.result_table)
        split.setSizes([300, 300])
        layout.addWidget(split, 1)
        content = _panel(layout)
        scroll = QScrollArea()
        scroll.setObjectName("resultsScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)
        return scroll

    def _build_compare_page(self) -> QWidget:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(_heading("Inspect comparison compatibility"))
        layout.addWidget(_wrap("Select real numerical datasets. Differences require known matching semantics and explicit receiver correspondence. Unknown metadata prevents a compatibility claim."))
        form = QFormLayout()
        self.baseline_combo = QComboBox()
        self.baseline_combo.setAccessibleName("Baseline result dataset")
        self.candidate_combo = QComboBox()
        self.candidate_combo.setAccessibleName("Candidate result dataset")
        form.addRow("Baseline", self.baseline_combo)
        form.addRow("Candidate", self.candidate_combo)
        layout.addLayout(form)
        inspect = QPushButton("Inspect selected datasets")
        inspect.clicked.connect(self.inspect_comparison)
        layout.addWidget(inspect, alignment=Qt.AlignmentFlag.AlignLeft)
        self.compare_details = QPlainTextEdit()
        self.compare_details.setReadOnly(True)
        self.compare_details.setAccessibleName("Comparison compatibility evidence")
        self.compare_details.setPlainText("No pair selected. Pointwise differences, reports and scenario editing require later integration gates.")
        layout.addWidget(self.compare_details, 1)
        return _panel(layout)

    def _build_outliner(self) -> None:
        dock = QDockWidget("Project objects", self)
        dock.setObjectName("outlinerDock")
        dock.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)
        body = QWidget()
        layout = QVBoxLayout(body)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search objects…")
        self.search.setAccessibleName("Search objects or result datasets")
        self.search.textChanged.connect(self._filter_outliner)
        self.search.returnPressed.connect(self._activate_first_match)
        layout.addWidget(self.search)
        self.outliner_stack = QStackedWidget()
        self.outliner = QTreeWidget()
        self.outliner.setObjectName("projectOutliner")
        self.outliner.setHeaderHidden(True)
        self.outliner.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.outliner.setAccessibleName("Project objects")
        self.outliner.itemSelectionChanged.connect(self._outliner_selection)
        self.outliner.installEventFilter(self)
        self.outliner.itemActivated.connect(lambda _item, _column: self.property_table.setFocus())
        self.result_catalog_tree = QTreeWidget()
        self.result_catalog_tree.setObjectName("resultCatalog")
        self.result_catalog_tree.setHeaderHidden(True)
        self.result_catalog_tree.setAccessibleName("Historical run result catalog")
        self.result_catalog_tree.itemSelectionChanged.connect(self._catalog_selection)
        self.outliner_stack.addWidget(self.outliner)
        self.outliner_stack.addWidget(self.result_catalog_tree)
        layout.addWidget(self.outliner_stack, 1)
        dock.setWidget(body)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, dock)
        self.outliner_dock = dock
        self.view_menu.addAction(dock.toggleViewAction())

    def _build_inspector(self) -> None:
        dock = QDockWidget("Inspector", self)
        dock.setObjectName("inspectorDock")
        body = QWidget()
        layout = QVBoxLayout(body)
        self.inspector_title = _heading("No selection")
        layout.addWidget(self.inspector_title)
        self.property_table = QTableWidget(0, 2)
        self.property_table.setObjectName("propertyTable")
        self.property_table.setAccessibleName("Selected objects typed properties")
        self.property_table.setHorizontalHeaderLabels(["Property / unit", "Value"])
        self.property_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.property_table.setColumnWidth(0, 145)
        self.property_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.property_table.setMinimumWidth(250)
        self.property_table.verticalHeader().hide()
        self.property_table.setAlternatingRowColors(True)
        self.property_table.itemChanged.connect(self._property_changed)
        self.property_table.installEventFilter(self)
        layout.addWidget(self.property_table, 1)
        self.material_label = QLabel("Assign project material to selected surface groups")
        self.material_label.setWordWrap(True)
        layout.addWidget(self.material_label)
        self.material_combo = QComboBox()
        self.material_combo.setAccessibleName("Project material for selected surface groups")
        layout.addWidget(self.material_combo)
        self.assign_button = QPushButton("Assign material to selection")
        self.assign_button.clicked.connect(self.assign_selected_material)
        layout.addWidget(self.assign_button)
        self.inspector_issue = _wrap()
        self.inspector_issue.setObjectName("validationIssue")
        layout.addWidget(self.inspector_issue)
        dock.setWidget(body)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
        self.inspector_dock = dock
        self.view_menu.addAction(dock.toggleViewAction())
        self.view_menu.addAction(self._action("Reset workspace layout", self._reset_layout))

    def _build_activity(self) -> None:
        dock = QDockWidget("Activity — observed jobs and messages", self)
        dock.setObjectName("activityDock")
        self.activity = QPlainTextEdit()
        self.activity.setReadOnly(True)
        self.activity.setMaximumBlockCount(3000)
        self.activity.setAccessibleName("Calculation and application messages")
        dock.setWidget(self.activity)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, dock)
        self.activity_dock = dock
        self.view_menu.addAction(dock.toggleViewAction())
        self.resizeDocks([self.outliner_dock, self.inspector_dock], [245, 290], Qt.Orientation.Horizontal)
        self.resizeDocks([dock], [125], Qt.Orientation.Vertical)

    def set_theme(self, theme: str) -> None:
        if theme not in ("system", "light", "dark"):
            raise ValueError("Choose system, light or dark appearance")
        self.theme = theme
        self._save_appearance()

    def set_density(self, density: str) -> None:
        if density not in ("comfortable", "compact"):
            raise ValueError("Choose comfortable or compact density")
        self.density = density
        self._save_appearance()

    def set_text_scale(self, scale: float) -> None:
        if scale not in (0.9, 1.0, 1.25, 1.5):
            raise ValueError("Choose an available text size")
        self.text_scale = scale
        self._save_appearance()

    def _save_appearance(self) -> None:
        self._settings.setValue("appearance/theme", self.theme)
        self._settings.setValue("appearance/density", self.density)
        self._settings.setValue("appearance/text_scale", self.text_scale)
        self._settings.sync()
        self._apply_appearance()

    def _apply_appearance(self) -> None:
        palette = QPalette(QApplication.style().standardPalette())
        if self.theme != "system":
            dark = self.theme == "dark"
            colors = {
                QPalette.ColorRole.Window: "#17232f" if dark else "#f7f9fb",
                QPalette.ColorRole.WindowText: "#e1eaf2" if dark else "#19344d",
                QPalette.ColorRole.Base: "#1d2c3a" if dark else "#ffffff",
                QPalette.ColorRole.AlternateBase: "#243544" if dark else "#edf2f6",
                QPalette.ColorRole.Text: "#e1eaf2" if dark else "#19344d",
                QPalette.ColorRole.Button: "#2a3e50" if dark else "#eef3f7",
                QPalette.ColorRole.ButtonText: "#e1eaf2" if dark else "#19344d",
                QPalette.ColorRole.Highlight: "#2d70b6" if dark else "#1c65b9",
                QPalette.ColorRole.HighlightedText: "#ffffff",
                QPalette.ColorRole.PlaceholderText: "#a8bdcf" if dark else "#526c83",
                QPalette.ColorRole.ToolTipBase: "#243544" if dark else "#ffffff",
                QPalette.ColorRole.ToolTipText: "#e1eaf2" if dark else "#19344d",
                QPalette.ColorRole.Link: "#7ab8ff" if dark else "#1c65b9",
                QPalette.ColorRole.LinkVisited: "#bc9ce8" if dark else "#7751a2",
                QPalette.ColorRole.Mid: "#466073" if dark else "#becbd6",
                QPalette.ColorRole.Dark: "#10202d" if dark else "#a0b2c1",
                QPalette.ColorRole.Light: "#587084" if dark else "#ffffff",
            }
            for role, color in colors.items():
                palette.setColor(role, QColor(color))
            for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText, QPalette.ColorRole.ButtonText):
                palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#8799aa" if dark else "#73869a"))
        QApplication.setPalette(palette)
        font = QFont(_BASE_FONT)
        font.setPointSizeF(_BASE_FONT.pointSizeF()*self.text_scale)
        QApplication.setFont(font)
        self.theme_actions[self.theme].setChecked(True)
        self.density_actions[self.density].setChecked(True)
        self.scale_actions[self.text_scale].setChecked(True)
        self._apply_style()
        row_height = round((24 if self.density == "compact" else 30)*self.text_scale)
        self.property_table.verticalHeader().setDefaultSectionSize(row_height)
        self.result_table.verticalHeader().setDefaultSectionSize(row_height)
        self.result_semantics.setFixedHeight(round(72*self.text_scale))
        issue = self.inspector_issue.text()
        self._refresh_inspector()
        self.inspector_issue.setText(issue)
        self.viewport.update()
        self.curve_plot.update()
        self.receiver_map.update()

    def _apply_style(self) -> None:
        palette = QApplication.palette()
        dark = palette.color(QPalette.ColorRole.Window).lightness() < 128
        window = palette.color(QPalette.ColorRole.Window).name()
        base = palette.color(QPalette.ColorRole.Base).name()
        alternate = palette.color(QPalette.ColorRole.AlternateBase).name()
        text = palette.color(QPalette.ColorRole.Text).name()
        muted = "#a8bdcf" if dark else "#526c83"
        border = "#435b6e" if dark else "#ccd7e1"
        accent = palette.color(QPalette.ColorRole.Highlight).name()
        selected_text = palette.color(QPalette.ColorRole.HighlightedText).name()
        warning = "#ffb995" if dark else "#984427"
        disabled = "#43586b" if dark else "#b2c0cf"
        pad = 4 if self.density == "compact" else 7
        tab_pad = 7 if self.density == "compact" else 10
        title_size = 11*self.text_scale
        self.setStyleSheet(f"""
            QMainWindow {{ background: {window}; }}
            QToolBar {{ spacing: 7px; padding: {pad}px; border-bottom: 1px solid {border}; }}
            QTabBar::tab {{ background: {alternate}; color: {text}; padding: {tab_pad}px 22px;
                            margin-right: 5px; border-radius: 5px; }}
            QTabBar::tab:selected {{ background: {accent}; color: {selected_text}; font-weight: 600; }}
            QLabel#projectContext, QLabel#sectionHeading {{ color: {text}; font-size: {title_size}pt; font-weight: 600; }}
            QLabel#secondaryContext, QLabel#mutedText {{ color: {muted}; }}
            QLabel#jobContext {{ color: {muted}; padding: {pad}px; }}
            QLabel#validationIssue {{ color: {warning}; }}
            QPushButton {{ padding: {pad}px 10px; }}
            QPushButton#primaryButton {{ background: {accent}; color: {selected_text}; border: 1px solid {accent};
                                        border-radius: 4px; padding: {pad+2}px 16px; }}
            QPushButton#primaryButton:disabled {{ background: {disabled}; border-color: {disabled}; }}
            QLineEdit, QComboBox {{ padding: {pad}px; }}
            QTreeWidget, QTableView, QPlainTextEdit {{ background: {base}; alternate-background-color: {alternate};
                                                    color: {text}; border: 1px solid {border}; border-radius: 3px; }}
            QPlainTextEdit#resultSemantics {{ color: {muted}; background: {window}; border: 0; }}
            QDockWidget::title {{ background: {alternate}; padding: {pad}px; color: {text}; }}
            QHeaderView::section {{ background: {alternate}; color: {text}; padding: {pad}px; border: 0; }}
            QProgressBar {{ border: 0; background: {alternate}; max-height: 6px; }}
            QProgressBar::chunk {{ background: {accent}; }}
            QLineEdit:focus, QComboBox:focus, QPushButton:focus, QTreeView:focus, QTableView:focus {{
                border: 2px solid {accent};
            }}
        """)

    def _task(self, operation: Callable, done: Callable, failed: Callable | None = None) -> None:
        task = _Task(operation)
        self._tasks.add(task)
        def finish(result: Any) -> None:
            self._tasks.discard(task)
            done(result)
        def error(message: str) -> None:
            self._tasks.discard(task)
            (failed or self._report_error)(message)
        task.signals.finished.connect(finish)
        task.signals.failed.connect(error)
        QThreadPool.globalInstance().start(task)

    def set_document(self, document: Any) -> None:
        for unsubscribe in self._subscriptions:
            unsubscribe()
        self._subscriptions.clear()
        self.document = document
        self.catalog = None
        self._runs_to_index.clear()
        self.result_query.set(ResultQuery())
        self.result_table_model.set_dataset(None)
        self.curve_plot.set_columns(())
        self._entity_items.clear()
        self._result_items.clear()
        self._refreshing = True
        self.outliner.clear()
        if document is not None:
            for kind, label in _KIND_LABELS:
                entities = document.entities(kind)
                if not entities:
                    continue
                group = QTreeWidgetItem(self.outliner, [f"{label} ({len(entities)})"])
                group.setFlags(group.flags() & ~Qt.ItemFlag.ItemIsSelectable)
                for entity in entities:
                    item = QTreeWidgetItem(group, [entity.label])
                    item.setData(0, Qt.ItemDataRole.UserRole, entity.ref.entity_id)
                    self._entity_items[entity.ref.entity_id] = item
                group.setExpanded(kind in (EntityKind.SURFACE, EntityKind.SOURCE, EntityKind.POINT_RECEIVER))
            self._subscriptions.append(document.selection.changed.subscribe(self._selection_changed))
            self._subscriptions.append(document.commands.changed.subscribe(lambda _: self._document_edited()))
            self.run_storage.setText(str(document.source_path.parent / (document.source_path.stem+"-runs")))
        self._refreshing = False
        try:
            self.viewport.set_document(document)
        except Exception as exc:
            self.viewport.set_geometry(None)
            self._report_error(f"Geometry could not be read: {exc}")
        self._refresh_context()
        self._refresh_inspector()
        self._method_changed()
        self._load_catalog()
        self.document_changed.emit(document)

    def open_project(self, path: str | Path) -> bool:
        """Synchronous programmatic open; file-dialog action uses a worker."""
        try:
            from .model import ProjectDocument
            document = ProjectDocument.open(Path(path))
            self.set_document(document)
        except Exception as exc:
            self._report_error(f"Could not open project: {exc}")
            return False
        self._message(f"Opened {path}")
        return True

    def _choose_project(self) -> None:
        if not self._confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Open I-Simpa project", "", "I-Simpa projects (*.proj);;All files (*)")
        if not path:
            return
        from .model import ProjectDocument
        self.open_action.setEnabled(False)
        self._message(f"Opening {path}…")
        def done(document: Any) -> None:
            self.open_action.setEnabled(True)
            self.set_document(document)
            self._message(f"Opened {path}")
        def failed(message: str) -> None:
            self.open_action.setEnabled(True)
            self._report_error(f"Could not open project: {message}")
        self._task(lambda: ProjectDocument.open(Path(path)), done, failed)

    def save_copy(self, path: str | Path) -> bool:
        if self.document is None or self._preparing:
            return False
        try:
            result = self.document.save_copy(Path(path))
        except Exception as exc:
            self._report_error(f"Could not save upgraded copy: {exc}")
            return False
        self._refresh_context()
        self._message(f"Verified upgraded copy saved: {path}")
        return True

    def _choose_save(self) -> None:
        if self.document is None:
            return
        source = self.document.source_path
        path, _ = QFileDialog.getSaveFileName(self, "Save upgraded copy", str(source.with_name(source.stem+"-upgraded.proj")), "I-Simpa projects (*.proj)")
        if path:
            self.save_copy(path)

    def _choose_recovery(self) -> None:
        if self.document is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Write recovery copy", str(self.document.source_path.with_name(self.document.source_path.stem+"-recovery.proj")), "I-Simpa projects (*.proj)")
        if path:
            try:
                self.document.write_recovery(Path(path))
                self._message(f"Recovery copy written: {path}")
            except Exception as exc:
                self._report_error(str(exc))

    def _autosave_recovery(self) -> None:
        if self.document is None or not self.document.dirty or self._preparing or self.document.read_only:
            return
        try:
            location = Path(self.run_storage.text()).expanduser() / "recovery"
            location.mkdir(parents=True, exist_ok=True)
            target = location / f"{self.document.project_id}.proj"
            self.document.write_recovery(target)
            self._message(f"Automatic recovery copy: {target}")
        except Exception as exc:
            self._report_error(f"Recovery copy could not be written: {exc}")

    def _confirm_discard(self) -> bool:
        if self._preparing:
            self._report_error("Wait for input capture to finish before replacing the project.")
            return False
        if self.document is None or not self.document.dirty:
            return True
        answer = QMessageBox.question(self, "Unsaved project changes",
                                      "Save an upgraded copy before closing this editable project?",
                                      QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel)
        if answer == QMessageBox.StandardButton.Save:
            self._choose_save()
            return not self.document.dirty
        return answer == QMessageBox.StandardButton.Discard

    def _refresh_context(self) -> None:
        doc = self.document
        available = doc is not None
        editable = available and not doc.read_only and not self._preparing
        self.save_action.setEnabled(editable)
        self.recovery_action.setEnabled(available and not self._preparing)
        can_queue = editable and not any(state not in TERMINAL_STATES for state in self._job_states.values())
        self.run_action.setEnabled(can_queue)
        self.queue_button.setEnabled(can_queue)
        self.property_table.setEnabled(editable)
        self.open_action.setEnabled(not self._preparing)
        self.undo_action.setEnabled(editable and bool(doc.commands.undo_label))
        self.redo_action.setEnabled(editable and bool(doc.commands.redo_label))
        self.undo_action.setText("Undo "+doc.commands.undo_label if available and doc.commands.undo_label else "Undo")
        self.redo_action.setText("Redo "+doc.commands.redo_label if available and doc.commands.redo_label else "Redo")
        if not available:
            self.context_edit.setText("No editable project · Open a project to begin")
            self.setWindowTitle("I-Simpa — Workbench alpha")
            self.study_summary.setText("No editable project")
            return
        dirty = " • Unsaved" if doc.dirty else " • Saved"
        mode = " • Read only: unsupported schema" if doc.read_only else dirty
        scenario_label = getattr(doc, "scenario_label", "Imported scenario")
        self.context_edit.setText(f"Editing: {doc.title or doc.source_path.stem} / {scenario_label}{mode}")
        self.setWindowTitle(f"{doc.source_path.stem}{' *' if doc.dirty else ''} — I-Simpa Workbench alpha")
        self.study_summary.setText(
            f"{len(doc.entities(EntityKind.SURFACE))} surface groups · "
            f"{len(doc.entities(EntityKind.SOURCE))} sources · "
            f"{len(doc.entities(EntityKind.POINT_RECEIVER))} point receivers · "
            f"{len(doc.entities(EntityKind.SURFACE_RECEIVER))} surface receivers · "
            f"{len(doc.entities(EntityKind.FITTING_ZONE))} fitting zones")

    def _document_edited(self) -> None:
        self._refresh_context()
        # A delegate must finish committing before its table rows are rebuilt.
        if self.property_table.state() == QAbstractItemView.State.EditingState:
            QTimer.singleShot(0, self._refresh_inspector)
        else:
            self._refresh_inspector()
        self.viewport.update()

    def _selection_changed(self, refs: tuple) -> None:
        self._refreshing = True
        self.outliner.clearSelection()
        for ref in refs:
            item = self._entity_items.get(ref.entity_id)
            if item:
                item.setSelected(True)
        self._refreshing = False
        self._refresh_inspector()

    def _outliner_selection(self) -> None:
        if self._refreshing or self.document is None:
            return
        refs = []
        for item in self.outliner.selectedItems():
            entity_id = item.data(0, Qt.ItemDataRole.UserRole)
            if entity_id:
                refs.append(self.document.entity(entity_id).ref)
        self.document.selection.set(refs)

    def _viewport_selection(self, entity_id: str, additive: bool, toggle: bool) -> None:
        if self.document is None:
            return
        try:
            ref = self.document.entity(entity_id).ref
            selected = list(self.document.selection.items) if additive or toggle else []
            if toggle and ref in selected:
                selected.remove(ref)
            elif ref not in selected:
                selected.append(ref)
            self.document.selection.set(selected)
        except Exception as exc:
            self._report_error(str(exc))

    def _selected_entities(self) -> list:
        return [self.document.entity(ref.entity_id) for ref in self.document.selection.items] if self.document else []

    def _refresh_inspector(self) -> None:
        blocker = QSignalBlocker(self.property_table)
        self.property_table.setRowCount(0)
        self._inspector_keys.clear()
        self.material_combo.clear()
        self.material_combo.addItem("Choose material…", None)
        self.inspector_issue.clear()
        entities = self._selected_entities()
        self.inspector_title.setText(f"{len(entities)} selected object{'s' if len(entities) != 1 else ''}" if entities else "No selection")
        surface_only = bool(entities) and all(entity.ref.kind == EntityKind.SURFACE for entity in entities)
        editable = self.document is not None and not self.document.read_only and not self._preparing
        self.assign_button.setEnabled(surface_only and editable)
        self.material_combo.setEnabled(surface_only and editable)
        if self.document:
            for material in self.document.materials():
                self.material_combo.addItem(material.label, material.ref.entity_id)
        if not entities:
            return
        common = set(entities[0].properties).intersection(*(set(entity.properties) for entity in entities[1:]))
        common = {key for key in common
                  if all(entity.properties[key].spec == entities[0].properties[key].spec
                         for entity in entities)}
        def property_order(key: str) -> tuple:
            if key.startswith("position."):
                return (0, 0, key)
            if key.startswith("direction_dot."):
                return (1, 0, key)
            if key.startswith("spectrum."):
                frequency = key.split(".")[1]
                return (3, float(frequency) if frequency.isdigit() else math.inf, key)
            return (2, 0, entities[0].properties[key].spec.label.casefold(), key)
        for row, key in enumerate(sorted(common, key=property_order)):
            values = [entity.properties[key].value for entity in entities]
            aggregate = shared_value(values)
            spec = entities[0].properties[key].spec
            self.property_table.insertRow(row)
            label = "Material" if key == "idmat" else spec.label
            if key.startswith("position."):
                label = "Position "+key.rsplit(".", 1)[-1].upper()
            elif key.startswith("direction_dot."):
                label = "Direction point "+key.rsplit(".", 1)[-1].upper()
            elif key.startswith("spectrum."):
                band = key.split(".")[1]
                label = (band+" Hz" if band.isdigit() else "Global")+" · "+label
            if spec.unit:
                label = re.sub(r"\s*[\[(]"+re.escape(spec.unit)+r"[\])]\s*$", "", label)
            name = QTableWidgetItem(f"{label} [{spec.unit}]" if spec.unit else label)
            name.setToolTip(label)
            name.setFlags(name.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.property_table.setItem(row, 0, name)
            value = "Mixed" if aggregate.state == ValueState.MIXED else "Missing" if aggregate.state == ValueState.MISSING else str(aggregate.value)
            cell = QTableWidgetItem(value)
            cell.setData(Qt.ItemDataRole.UserRole, aggregate.state.value)
            cell.setToolTip(f"{spec.label}; {aggregate.state.value}; provenance: "+", ".join(sorted({entity.properties[key].provenance for entity in entities})))
            if spec.read_only or not editable or key == "idmat":
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
            if aggregate.state != ValueState.SHARED:
                cell.setForeground(self.palette().color(QPalette.ColorRole.PlaceholderText))
                font = cell.font()
                font.setItalic(True)
                cell.setFont(font)
            self.property_table.setItem(row, 1, cell)
            self._inspector_keys[row] = spec
        if surface_only:
            aggregate = shared_value([entity.properties.get("idmat").value if entity.properties.get("idmat") else None for entity in entities])
            if aggregate.state == ValueState.MIXED:
                self.material_combo.setItemText(0, "Mixed — choose to assign")
            elif aggregate.state == ValueState.SHARED:
                match = next((material.ref.entity_id for material in self.document.materials()
                              if material.native_key == str(aggregate.value)), None)
                index = self.material_combo.findData(match)
                if index > 0:
                    self.material_combo.setCurrentIndex(index)
        del blocker

    def _property_changed(self, item: QTableWidgetItem) -> None:
        if item.column() != 1 or self.document is None or self._preparing:
            return
        spec = self._inspector_keys.get(item.row())
        if spec is None:
            return
        text = item.text().strip()
        if text in ("Mixed", "Missing") and item.data(Qt.ItemDataRole.UserRole) != ValueState.SHARED.value:
            return
        try:
            if spec.value_type in ("float", "double", "number"):
                value = float(text)
            elif spec.value_type in ("int", "integer"):
                value = int(text)
            elif spec.value_type in ("bool", "boolean"):
                if text.lower() not in ("true", "false", "1", "0", "yes", "no"):
                    raise ValueError("Enter true or false")
                value = text.lower() in ("true", "1", "yes")
            else:
                value = text
            ids = [entity.ref.entity_id for entity in self._selected_entities()]
            self.document.set_property(ids, spec.key, value)
        except Exception as exc:
            message = str(exc)
            def restore() -> None:
                self._refresh_inspector()
                self.inspector_issue.setText(message)
            if self.property_table.state() == QAbstractItemView.State.EditingState:
                QTimer.singleShot(0, restore)
            else:
                restore()
            self._message(f"Edit rejected: {message}")

    def assign_selected_material(self, material_id: str | None = None) -> bool:
        if isinstance(material_id, bool):
            material_id = None
        material_id = material_id or self.material_combo.currentData()
        if self.document is None or not material_id or self._preparing:
            return False
        try:
            self.document.assign_material([entity.ref.entity_id for entity in self._selected_entities()], material_id)
        except Exception as exc:
            self.inspector_issue.setText(str(exc))
            self._message(f"Assignment rejected: {exc}")
            return False
        self._message("Material assignment committed as one undoable command.")
        return True

    def _undo(self) -> None:
        if self.document is not None and not self._preparing:
            self.document.commands.undo()

    def _redo(self) -> None:
        if self.document is not None and not self._preparing:
            self.document.commands.redo()

    def _filter_outliner(self, text: str) -> None:
        tree = self.outliner if self.outliner_stack.currentIndex() == 0 else self.result_catalog_tree
        needle = text.casefold()
        for index in range(tree.topLevelItemCount()):
            group = tree.topLevelItem(index)
            visible = False
            for child_index in range(group.childCount()):
                child = group.child(child_index)
                match = needle in child.text(0).casefold() or needle in group.text(0).casefold()
                child.setHidden(not match)
                visible |= match
            group.setHidden(not visible and needle not in group.text(0).casefold())
            if needle and visible:
                group.setExpanded(True)

    def _workspace_changed(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        self.outliner_stack.setCurrentIndex(1 if index >= 2 else 0)
        self.outliner_dock.setWindowTitle("Run catalog" if index >= 2 else "Project objects")
        self.inspector_dock.setVisible(index in (0, 1))
        self.search.setPlaceholderText("Search datasets…" if index >= 2 else "Search objects…")
        self._filter_outliner(self.search.text())

    def _method_changed(self, *_args: Any) -> None:
        root = Path(__file__).resolve().parents[3]
        method = self.method_combo.currentData()
        candidates = ([root/"build/legacy/src/ctr/classicalTheory", root/"build/bin/core/classicalTheory"] if method == "ctr"
                      else [root/"build/legacy/src/spps/spps", root/"build/bin/core/spps"])
        for candidate in candidates:
            if candidate.is_file():
                self.engine_path.setText(str(candidate))
                break
        else:
            self.engine_path.clear()

    def _choose_file_into(self, field: QLineEdit, title: str) -> None:
        path, _ = QFileDialog.getOpenFileName(self, title, field.text())
        if path:
            field.setText(path)

    def _choose_storage(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Choose run storage", self.run_storage.text())
        if path:
            self.run_storage.setText(path)

    def queue_run(self) -> None:
        if self.document is None or self._preparing:
            return
        if any(state not in TERMINAL_STATES for state in self._job_states.values()):
            self._report_error("A calculation is already queued or running. Wait for it to finish or cancel it before starting another.")
            return
        executable = Path(self.engine_path.text()).expanduser()
        if not executable.is_file():
            self._report_error("Select an existing calculation engine executable before queuing.")
            return
        if not self.run_storage.text().strip():
            self._report_error("Choose a run storage directory before queuing.")
            return
        from .execution import JobSupervisor, prepare_run
        if self.supervisor is None:
            self.supervisor = JobSupervisor()
        self._preparing = True
        self._refresh_context()
        self.assign_button.setEnabled(False)
        self.run_status.setText("Preparing: capturing validated inputs and engine identity. Document editing resumes when capture finishes.")
        self.job_progress.setRange(0, 0)
        doc, method = self.document, self.method_combo.currentData()
        mesher = Path(self.mesher_path.text()).expanduser() if self.mesher_path.text().strip() else None
        storage = Path(self.run_storage.text()).expanduser()
        def ready(prepared: Any) -> None:
            self._preparing = False
            self._refresh_context()
            self._refresh_inspector()
            snapshot, stages = prepared
            self._snapshots[snapshot.run_id] = snapshot
            try:
                run_id = self.supervisor.submit(snapshot, stages)
            except Exception as exc:
                failed(str(exc))
                return
            self._job_states[run_id] = JobState.QUEUED
            if self._active_run_id is None:
                self._active_run_id = run_id
            self.cancel_button.setEnabled(True)
            self._refresh_context()
            self._message(f"Queued frozen run {snapshot.run_id}; input directory: {snapshot.directory}")
        def failed(message: str) -> None:
            self._preparing = False
            self._refresh_context()
            self._refresh_inspector()
            self.job_progress.setRange(0, 1)
            self.job_progress.setValue(0)
            self.run_status.setText("Preparation failed: "+message)
            self._report_error(message)
        self._task(lambda: prepare_run(doc, method, executable, storage, mesher=mesher), ready, failed)

    def cancel_run(self) -> None:
        if self.supervisor is not None and self._active_run_id:
            self.supervisor.cancel(self._active_run_id)

    def _poll_jobs(self) -> None:
        if self.supervisor is None:
            return
        events = self.supervisor.drain_events()
        for event in events:
            self._job_states[event.run_id] = event.state
            label = event.state.value.replace("_", " ").capitalize()
            if self._active_run_id is not None and event.run_id != self._active_run_id:
                self._message(f"[{event.run_id}] {label}: {event.message}")
                continue
            if self._active_run_id is None and event.state not in TERMINAL_STATES:
                self._active_run_id = event.run_id
            self.active_job_label.setText(f"{event.run_id[:12]} · {label}")
            self.run_status.setText(f"{label}: {event.message}")
            self._message(f"[{event.run_id}] {label}: {event.message}")
            if event.progress is None and event.state not in TERMINAL_STATES:
                self.job_progress.setRange(0, 0)
            else:
                self.job_progress.setRange(0, 100)
                self.job_progress.setValue(round(event.progress*100) if event.progress is not None else 100 if event.state == JobState.SUCCEEDED else 0)
            if event.state in TERMINAL_STATES:
                snapshot = self._snapshots.get(event.run_id)
                if snapshot is not None:
                    self._index_run(snapshot)
                if event.run_id == self._active_run_id:
                    self._active_run_id = next((run_id for run_id, state in self._job_states.items()
                                                if state not in TERMINAL_STATES), None)
                self.cancel_button.setEnabled(self._active_run_id is not None)
        if events:
            self._refresh_context()

    def _load_catalog(self) -> None:
        self._catalog_generation += 1
        generation, document = self._catalog_generation, self.document
        self.result_catalog_tree.clear()
        self.baseline_combo.clear()
        self.candidate_combo.clear()
        self.receiver_map.entries = ()
        self.receiver_map.update()
        if document is None:
            return
        # Capture authoritative archive bytes on the UI thread before worker I/O.
        # The indexing worker never reads a document that can be edited meanwhile.
        members = document.archive_members()
        archived = SimpleNamespace(archive_members=lambda: members)
        cache = Path(self._temporary.path())/"historical"
        from .results import ResultCatalog
        self.result_semantics.setText("Indexing archived results… You can continue working on the model.")
        def current() -> bool:
            return self.document is document and self._catalog_generation == generation
        def ready(catalog: Any) -> None:
            if not current():
                return
            self.catalog = catalog
            self._populate_catalog()
            self.result_semantics.setText("Choose a numerical dataset in the run catalog. Historical provenance remains unknown unless captured.")
            pending, self._runs_to_index = self._runs_to_index, []
            for snapshot in pending:
                self._index_run(snapshot)
        def failed(message: str) -> None:
            if current():
                self._report_error("Historical result catalog unavailable: "+message)
        self._task(lambda: ResultCatalog.from_document(archived, cache), ready, failed)

    def _index_run(self, snapshot: Any) -> None:
        if self.document is None or snapshot.project_id != self.document.project_id:
            return
        if self.catalog is None:
            self._runs_to_index.append(snapshot)
            return
        catalog, document = self.catalog, self.document
        generation = self._catalog_generation
        def current() -> bool:
            return self.catalog is catalog and self.document is document and self._catalog_generation == generation
        def ready(_result: Any) -> None:
            if current():
                self._populate_catalog()
                self._message(f"Indexed actual outputs from run {snapshot.run_id}.")
        def failed(message: str) -> None:
            if current():
                self._report_error("Run ended but outputs could not be indexed: "+message)
        self._task(lambda: catalog.add_run(snapshot.directory, snapshot.run_id), ready, failed)

    def _populate_catalog(self) -> None:
        self.result_catalog_tree.clear()
        self._result_items.clear()
        self.baseline_combo.clear()
        self.candidate_combo.clear()
        groups: dict[str, QTreeWidgetItem] = {}
        for entry in self.catalog.entries if self.catalog is not None else ():
            if entry.kind != "table":
                continue
            group = groups.get(entry.run_id)
            if group is None:
                group = QTreeWidgetItem(self.result_catalog_tree, [entry.run_label])
                group.setFlags(group.flags() & ~Qt.ItemFlag.ItemIsSelectable)
                groups[entry.run_id] = group
            item = QTreeWidgetItem(group, [entry.label])
            item.setData(0, Qt.ItemDataRole.UserRole, entry.dataset_id)
            item.setToolTip(0, f"Integrity: {entry.integrity}; provenance: {entry.provenance}")
            self._result_items[entry.dataset_id] = item
            self.baseline_combo.addItem(f"{entry.run_label} / {entry.label}", entry.dataset_id)
            self.candidate_combo.addItem(f"{entry.run_label} / {entry.label}", entry.dataset_id)
        if self.result_catalog_tree.topLevelItemCount():
            self.result_catalog_tree.topLevelItem(0).setExpanded(True)
        self.receiver_map.entries = tuple(self.catalog.entries) if self.catalog is not None else ()
        self.receiver_map.update()
        self._filter_outliner(self.search.text())

    def _catalog_selection(self) -> None:
        selected = self.result_catalog_tree.selectedItems()
        if not selected or self.catalog is None:
            return
        dataset_id = selected[0].data(0, Qt.ItemDataRole.UserRole)
        entry = next((entry for entry in self.catalog.entries if entry.dataset_id == dataset_id), None)
        if entry is None:
            return
        query = ResultQuery(run_id=entry.run_id, dataset_id=entry.dataset_id,
                            receiver_id=entry.receiver_id)
        generation = self.result_query.set(query)
        self.result_semantics.setText(f"Loading {entry.label} from {entry.run_label}…")
        catalog = self.catalog
        self._task(lambda: catalog.load(dataset_id),
                   lambda dataset: self.result_query.accept(generation, dataset),
                   lambda message: self._result_load_failed(generation, message))

    def open_result(self, path: str | Path, run_id: str = "historical") -> None:
        from .results import read_gabe
        path = Path(path)
        # The reader uses run context plus canonical source path for identity.
        # Including it before I/O makes two external loads distinct generations.
        from .results import dataset_identity
        identity = dataset_identity(path, run_id)
        generation = self.result_query.set(ResultQuery(run_id=run_id, dataset_id=identity))
        self.workspaces.setCurrentIndex(2)
        self.result_semantics.setText(f"Loading {path.name}…")
        self._task(lambda: read_gabe(path, run_id),
                   lambda dataset: self.result_query.accept(generation, dataset),
                   lambda message: self._result_load_failed(generation, message))

    def _result_load_failed(self, generation: int, message: str) -> None:
        if generation == self.result_query.generation:
            self.result_semantics.setText("Result unavailable: "+message)
            self._report_error(message)

    def _choose_result(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Open numerical result", "", "GABE numerical results (*.gabe);;All files (*)")
        if path:
            self.open_result(path)

    def _query_changed(self, _query: ResultQuery) -> None:
        self.result_table_model.set_dataset(None)
        self.curve_plot.set_columns(())
        self.export_button.setEnabled(False)
        self.receiver_map.receiver_id = _query.receiver_id
        self.receiver_map.update()

    def _display_dataset(self, dataset: ResultDataset) -> None:
        entry = next((entry for entry in self.catalog.entries
                      if entry.dataset_id == dataset.dataset_id), None) if self.catalog is not None else None
        run_label = entry.run_label if entry else dataset.run_id
        self.context_view.setText(f"Viewing: {run_label} / {dataset.path.name} • {dataset.provenance} provenance")
        blocker = QSignalBlocker(self.result_column_combo)
        self.result_column_combo.clear()
        self.result_column_combo.addItem("All columns", None)
        for index, column in enumerate(dataset.columns):
            if any(isinstance(value, (int, float)) for value in column.values):
                self.result_column_combo.addItem(column.label, index)
                if column.quantity and column.quantity.quantity_id == self.result_query.query.quantity_id:
                    self.result_column_combo.setCurrentIndex(self.result_column_combo.count()-1)
        del blocker
        columns = self._query_columns(dataset)
        semantics = []
        for column in columns:
            quantity = column.quantity
            if quantity:
                semantics.append(f"{column.label}: {quantity.label}; {quantity.unit}; reference {quantity.reference or 'unknown'}; "
                                 f"weighting {quantity.weighting}; bands {quantity.bandwidth}; source {quantity.source_basis}; "
                                 f"domain {quantity.receiver_domain}; derivation {quantity.derivation}")
        summary = (semantics[0] if semantics else "Quantity semantics unknown; raw numerical samples shown without inferred units.")
        if len(semantics) > 1:
            summary += f"\n{len(semantics)} numeric quantities; select a column to inspect its semantics."
        self.result_semantics.setText(f"Provenance: {dataset.provenance} · Data validity: {dataset.validity}\n"+summary)
        self.result_semantics.setToolTip("\n".join(semantics))
        self.result_table_model.set_dataset(dataset, columns)
        self.curve_plot.set_columns(columns)
        self.export_button.setEnabled(True)
        self.receiver_map.receiver_id = dataset.receiver_id
        self.receiver_map.update()
        self._message(f"Loaded {dataset.path.name}: {self.result_table_model.rowCount()} underlying rows; provenance {dataset.provenance}")

    def _query_columns(self, dataset: ResultDataset) -> tuple:
        quantity_id = self.result_query.query.quantity_id
        if quantity_id is None:
            return dataset.columns
        return tuple(column for column in dataset.columns
                     if column.quantity is None or column.quantity.quantity_id == quantity_id)

    def _result_column_changed(self, index: int) -> None:
        dataset = self.result_query.dataset
        if dataset is None:
            return
        column_index = self.result_column_combo.itemData(index)
        quantity_id = (dataset.columns[column_index].quantity.quantity_id
                       if column_index is not None and dataset.columns[column_index].quantity else None)
        generation = self.result_query.set(replace(self.result_query.query, quantity_id=quantity_id))
        self.result_query.accept(generation, dataset)

    def _map_receiver_selected(self, receiver_id: str) -> None:
        if self.catalog is None:
            return
        current_run = self.result_query.query.run_id
        entry = next((entry for entry in self.catalog.entries
                      if entry.receiver_id == receiver_id and entry.run_id == current_run
                      and entry.dataset_id in self._result_items), None)
        if entry:
            self.result_catalog_tree.setCurrentItem(self._result_items[entry.dataset_id])

    def _choose_export(self) -> None:
        dataset = self.result_query.dataset
        if dataset is None:
            self._report_error("Load a numerical result before exporting.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export exact numerical samples", dataset.path.stem+".csv", "CSV numerical data (*.csv)")
        if path:
            try:
                from .results import export_csv
                selected = replace(dataset, columns=self.result_table_model.columns)
                export_csv(selected, Path(path))
                self._message(f"Exact numerical samples and semantics exported: {path}")
            except Exception as exc:
                self._report_error(str(exc))

    def inspect_comparison(self) -> None:
        if self.catalog is None or not self.baseline_combo.currentData() or not self.candidate_combo.currentData():
            self.compare_details.setPlainText("Load real project outputs before selecting a comparison pair.")
            return
        baseline_id, candidate_id = self.baseline_combo.currentData(), self.candidate_combo.currentData()
        catalog = self.catalog
        self.compare_details.setPlainText("Reading selected historical datasets…")
        self._task(lambda: (catalog.load(baseline_id), catalog.load(candidate_id)), self._show_comparison)

    def _show_comparison(self, datasets: tuple[ResultDataset, ResultDataset]) -> None:
        baseline, candidate = datasets
        from .results import comparison_issues
        issues = comparison_issues(baseline, candidate)
        def run_name(dataset: ResultDataset) -> str:
            entry = next((entry for entry in self.catalog.entries
                          if entry.dataset_id == dataset.dataset_id), None) if self.catalog is not None else None
            return entry.run_label if entry else dataset.run_id
        lines = [f"Baseline: {run_name(baseline)} / {baseline.path.name}",
                 f"Candidate: {run_name(candidate)} / {candidate.path.name}",
                 f"Baseline provenance: {baseline.provenance}; candidate provenance: {candidate.provenance}", ""]
        if issues:
            lines += ["Numerical differences unavailable:"] + ["• "+issue for issue in dict.fromkeys(issues)]
        else:
            lines += ["Metadata agrees for the inspected fields.",
                      "Pointwise differences still require an explicitly qualified spatial/time correspondence adapter."]
        lines += ["", "This inspection does not infer correspondence from row order or display labels."]
        self.compare_details.setPlainText("\n".join(lines))

    def _message(self, message: str) -> None:
        self.activity.appendPlainText(message)
        self.statusBar().showMessage(message, 15000)

    def _report_error(self, message: str) -> None:
        self._message("Error: "+str(message))
        self.inspector_issue.setText(str(message))
        self.activity_dock.show()

    def eventFilter(self, watched: QObject, event: Any) -> bool:
        if (watched is self.outliner and event.type() == QEvent.Type.KeyPress
                and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
                and self.outliner.selectedItems()):
            self.inspector_dock.show()
            if self.property_table.rowCount():
                self.property_table.setCurrentCell(0, 1)
            self.property_table.setFocus(Qt.FocusReason.ShortcutFocusReason)
            return True
        if (event.type() == QEvent.Type.KeyPress and watched is getattr(self, "property_table", None)
                and event.key() == Qt.Key.Key_F2):
            item = self.property_table.currentItem()
            if item is not None and item.flags() & Qt.ItemFlag.ItemIsEditable:
                self.property_table.editItem(item)
                return True
        return super().eventFilter(watched, event)

    def _focus_search(self) -> None:
        self.outliner_dock.show()
        self.search.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self.search.selectAll()

    def _activate_first_match(self) -> None:
        tree = self.outliner if self.outliner_stack.currentIndex() == 0 else self.result_catalog_tree
        for index in range(tree.topLevelItemCount()):
            group = tree.topLevelItem(index)
            if group.isHidden():
                continue
            for child_index in range(group.childCount()):
                child = group.child(child_index)
                if not child.isHidden():
                    tree.setCurrentItem(child)
                    tree.setFocus(Qt.FocusReason.ShortcutFocusReason)
                    return
        self.statusBar().showMessage("No matching objects or datasets.", 10000)

    def _next_region(self) -> None:
        primary = (self.viewport, self.method_combo, self.result_table, self.baseline_combo)[self.workspaces.currentIndex()]
        tree = self.outliner if self.outliner_stack.currentIndex() == 0 else self.result_catalog_tree
        regions = [self.workspaces, self.search, tree, primary, self.property_table, self.activity]
        current = QApplication.focusWidget()
        index = next((index for index, region in enumerate(regions)
                      if region is current or region.isAncestorOf(current)), -1) if current else -1
        for step in range(1, len(regions)+1):
            target = regions[(index+step) % len(regions)]
            if target.isVisible() and target.isEnabled():
                target.setFocus(Qt.FocusReason.ShortcutFocusReason)
                break

    def _reset_layout(self) -> None:
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.outliner_dock)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.inspector_dock)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.activity_dock)
        for dock in (self.outliner_dock, self.inspector_dock, self.activity_dock):
            dock.setFloating(False)
            dock.show()
        self.resizeDocks([self.outliner_dock, self.inspector_dock], [245, 290], Qt.Orientation.Horizontal)
        self.resizeDocks([self.activity_dock], [125], Qt.Orientation.Vertical)

    def _show_help(self) -> None:
        QMessageBox.information(self, "Workbench integration candidate",
            "Model, Simulate, Results and Compare share application contracts.\n\n"
            "Open / Save copy / Undo / Redo use native shortcuts. Ctrl or Command + 1–4 switches workspace. "
            "Ctrl/Command+F searches objects or datasets; Enter selects the first match. "
            "F6 cycles regions. F frames selection; Shift+F frames all.\n\n"
            "View → Appearance offers system/light/dark themes, compact/comfortable density and text scaling.\n\n"
            "Viewport: left click selects named surface groups, Shift adds, Ctrl/Command toggles; "
            "right drag orbits, middle drag pans, wheel zooms.\n\n"
            "This is an A05 integration candidate. Individual-face editing, scenario alternatives, "
            "pointwise comparisons, qualified accessibility and production packaging are pending. "
            "Unknown historical metadata remains unknown.")

    def closeEvent(self, event: Any) -> None:
        if self._tasks or self._preparing:
            self._report_error("A background read or input capture is still active. Wait for it to finish before closing.")
            event.ignore()
            return
        if not self._confirm_discard():
            event.ignore()
            return
        if self.supervisor is not None:
            self.supervisor.close()
        for unsubscribe in self._subscriptions:
            unsubscribe()
        self._subscriptions.clear()
        self._poll_timer.stop()
        self._recovery_timer.stop()
        event.accept()
