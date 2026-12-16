"""Toolkit adapter for inspecting and selecting the actual project mesh.

This CPU painter keeps the A05 renderer independent of wx/OpenGL event loops.
It renders imported triangles and resolves picks to persistent surface-group
identities. Individual face editing and GPU-scale rendering remain later work.
"""
from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPalette, QPen, QPolygonF, QWheelEvent
from PySide6.QtWidgets import QWidget


class SceneViewport(QWidget):
    selection_requested = Signal(str, bool, bool)
    view_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sceneViewport")
        self.setAccessibleName("Acoustic model viewport")
        self.setAccessibleDescription(
            "Imported geometry. Left click selects a surface group. "
            "Right drag orbits, middle drag pans, wheel zooms. "
            "Frame and orientation actions are available in the View menu.")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(240, 180)
        self.geometry_data: Any = None
        self.document: Any = None
        self.selected_ids: set[str] = set()
        self.center = (0.0, 0.0, 0.0)
        self.yaw = -0.65
        self.pitch = 0.55
        self.zoom = 1.0
        self.pan = QPointF()
        self.orthographic = True
        self.wireframe = False
        self.clip_fraction: float | None = None
        self._extent = 1.0
        self._drag_point: QPointF | None = None
        self._drag_button = Qt.MouseButton.NoButton
        self._unsubscribe = None

    def set_document(self, document: Any) -> None:
        if self._unsubscribe:
            self._unsubscribe()
            self._unsubscribe = None
        self.document = document
        self.selected_ids.clear()
        self.set_geometry(document.geometry() if document is not None else None)
        if document is not None:
            self._unsubscribe = document.selection.changed.subscribe(self._selection_changed)
            self._selection_changed(document.selection.items)

    def set_geometry(self, geometry: Any) -> None:
        self.geometry_data = geometry
        self.frame_all()

    def _selection_changed(self, refs: tuple) -> None:
        self.selected_ids = {ref.entity_id for ref in refs}
        self.update()

    def _frame_points(self, points: list[tuple[float, float, float]]) -> None:
        if points:
            minimum = [min(p[axis] for p in points) for axis in range(3)]
            maximum = [max(p[axis] for p in points) for axis in range(3)]
            self.center = tuple((lo + hi) / 2 for lo, hi in zip(minimum, maximum))
            # A sphere fit remains valid when orbiting after framing.
            self._extent = max(math.sqrt(sum((hi-lo)**2 for lo, hi in zip(minimum, maximum))), 0.01)
        else:
            self.center, self._extent = (0.0, 0.0, 0.0), 1.0
        self.zoom = 1.0
        self.pan = QPointF()
        self.update()
        self.view_changed.emit()

    def frame_all(self) -> None:
        points = list(self.geometry_data.vertices) if self.geometry_data else []
        self._frame_points(points)

    def frame_selection(self) -> None:
        if not self.geometry_data or not self.selected_ids:
            return
        indices = {index for face in self.geometry_data.faces
                   if face.entity_id in self.selected_ids for index in face.vertices}
        self._frame_points([self.geometry_data.vertices[index] for index in indices])

    def set_view(self, name: str) -> None:
        views = {"isometric": (-0.65, 0.55), "top": (0.0, math.pi/2),
                 "front": (0.0, 0.0), "right": (-math.pi/2, 0.0)}
        self.yaw, self.pitch = views.get(name.lower(), views["isometric"])
        self.update()
        self.view_changed.emit()

    def set_orthographic(self, enabled: bool) -> None:
        self.orthographic = enabled
        self.update()

    def set_wireframe(self, enabled: bool) -> None:
        self.wireframe = enabled
        self.update()

    def _camera(self, point: tuple[float, float, float]) -> tuple[float, float, float]:
        dx, dy, dz = (float(point[i])-self.center[i] for i in range(3))
        cy, sy, cp, sp = math.cos(self.yaw), math.sin(self.yaw), math.cos(self.pitch), math.sin(self.pitch)
        rx, ry = cy*dx-sy*dy, sy*dx+cy*dy
        return rx, cp*dz-sp*ry, sp*dz+cp*ry

    def project_point(self, point: tuple[float, float, float]) -> tuple[QPointF, float]:
        x, y, depth = self._camera(point)
        scale = min(self.width(), self.height()) * 0.83 / self._extent * self.zoom
        if not self.orthographic:
            distance = max(self._extent * 2.5, 0.01)
            scale *= distance / max(distance-depth, distance*0.05)
        return QPointF(self.width()/2 + self.pan.x() + x*scale,
                       self.height()/2 + self.pan.y() - y*scale), depth

    def _projected_faces(self) -> list[tuple[float, Any, QPolygonF]]:
        if not self.geometry_data:
            return []
        projected = [self.project_point(vertex) for vertex in self.geometry_data.vertices]
        result = []
        for face in self.geometry_data.faces:
            if len(face.vertices) < 3 or any(index < 0 or index >= len(projected) for index in face.vertices):
                continue
            if self.clip_fraction is not None:
                ceiling = self.center[2] + (self.clip_fraction - 0.5) * self._extent
                if all(self.geometry_data.vertices[index][2] > ceiling for index in face.vertices):
                    continue
            depth = sum(projected[index][1] for index in face.vertices) / len(face.vertices)
            result.append((depth, face, QPolygonF([projected[index][0] for index in face.vertices])))
        return sorted(result, key=lambda entry: entry[0])

    def pick_entity_at(self, point: QPointF) -> str | None:
        for _depth, face, polygon in reversed(self._projected_faces()):
            if polygon.containsPoint(point, Qt.FillRule.OddEvenFill):
                return face.entity_id or None
        return None

    def paintEvent(self, _event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), self.palette().color(QPalette.ColorRole.AlternateBase))
        if not self.geometry_data or not self.geometry_data.vertices:
            painter.setPen(self.palette().color(QPalette.ColorRole.PlaceholderText))
            painter.drawText(self.rect().adjusted(30, 25, -30, -25),
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                             "Open an I-Simpa project to inspect its geometry.\n"
                             "Surface-group selection is shared with the outliner and inspector.")
            return
        dark = self.palette().color(QPalette.ColorRole.Window).lightness() < 128
        colors = (("#577b9b", "#638f94", "#9c8c6b", "#7182ac", "#6e986e", "#9f7897") if dark
                  else ("#bdcfde", "#c8d7d9", "#d9d3c5", "#c7cfe1", "#c8d9ca", "#d7cbd3"))
        for _depth, face, polygon in self._projected_faces():
            selected = face.entity_id in self.selected_ids
            color = (self.palette().color(QPalette.ColorRole.Highlight) if selected
                     else QColor(colors[face.group_index % len(colors)]))
            color.setAlpha(175 if selected else 105)
            painter.setBrush(Qt.BrushStyle.NoBrush if self.wireframe and not selected else color)
            stroke = (self.palette().color(QPalette.ColorRole.Highlight).lighter(150 if dark else 100)
                      if selected else QColor("#a9bfd2" if dark else "#71889b"))
            painter.setPen(QPen(stroke, 1.5 if selected else 0.65))
            painter.drawPolygon(polygon)
        painter.setPen(self.palette().color(QPalette.ColorRole.Text))
        label = f"{len(self.geometry_data.faces):,} triangles · metres · surface-group selection"
        painter.drawText(16, 24, label)
        painter.drawText(16, self.height()-14,
                         "Right drag: orbit    Middle drag: pan    Wheel: zoom")
        self._draw_orientation(painter)
        if self.hasFocus():
            painter.setPen(QPen(self.palette().color(QPalette.ColorRole.Highlight), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(self.rect().adjusted(1, 1, -2, -2))

    def _draw_orientation(self, painter: QPainter) -> None:
        origin = QPointF(self.width()-51, self.height()-53)
        dark = self.palette().color(QPalette.ColorRole.Window).lightness() < 128
        for name, vector, color in (("X", (1, 0, 0), "#f28c8c" if dark else "#b14a4a"),
                                    ("Y", (0, 1, 0), "#83d3a7" if dark else "#3d815e"),
                                    ("Z", (0, 0, 1), "#8dc0f6" if dark else "#3b71af")):
            point = tuple(self.center[i]+vector[i] for i in range(3))
            x, y, _ = self._camera(point)
            end = origin + QPointF(x*26, -y*26)
            painter.setPen(QPen(QColor(color), 1.7))
            painter.drawLine(origin, end)
            painter.drawText(end + QPointF(3, -3), name)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.setFocus()
        if event.button() == Qt.MouseButton.LeftButton:
            entity_id = self.pick_entity_at(event.position())
            modifiers = event.modifiers()
            toggle = bool(modifiers & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier))
            additive = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)
            if entity_id:
                self.selection_requested.emit(entity_id, additive, toggle)
            elif self.document is not None and not additive and not toggle:
                self.document.selection.set(())
        elif event.button() in (Qt.MouseButton.RightButton, Qt.MouseButton.MiddleButton):
            self._drag_point, self._drag_button = event.position(), event.button()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_point is not None:
            delta = event.position() - self._drag_point
            self._drag_point = event.position()
            if self._drag_button == Qt.MouseButton.RightButton:
                self.yaw += delta.x()*0.01
                self.pitch = max(-math.pi/2, min(math.pi/2, self.pitch + delta.y()*0.01))
            else:
                self.pan += delta
            self.update()
            self.view_changed.emit()
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_point = None
        self._drag_button = Qt.MouseButton.NoButton
        self.unsetCursor()
        event.accept()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.frame_selection()
        event.accept()

    def wheelEvent(self, event: QWheelEvent) -> None:
        self.zoom = max(0.04, min(100.0, self.zoom*math.exp(event.angleDelta().y()/1200)))
        self.update()
        self.view_changed.emit()
        event.accept()

    def keyPressEvent(self, event: Any) -> None:
        if event.key() == Qt.Key.Key_Escape and self.document is not None:
            self.document.selection.set(())
            event.accept()
        elif event.key() == Qt.Key.Key_F:
            self.frame_selection() if self.selected_ids else self.frame_all()
            event.accept()
        else:
            super().keyPressEvent(event)
