"""Offscreen integration checks against actual archived I-Simpa project data."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from PySide6.QtCore import QPoint, Qt, QSettings, QTimer
from PySide6.QtTest import QTest
from PySide6.QtGui import QFontMetrics, QPalette
from PySide6.QtWidgets import QApplication

from isimpa_workbench.contracts import EntityKind
from isimpa_workbench.model import ProjectDocument
from isimpa_workbench.ui import MainWindow

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj"


class WorkbenchUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.document = ProjectDocument.open(PROJECT)
        self.preferences = QSettings(str(Path(self.temporary.name)/"appearance.ini"), QSettings.Format.IniFormat)
        self.window = MainWindow(self.document, settings=self.preferences)
        self.window.show()
        self.app.processEvents()
        self.wait_until(lambda: self.window.catalog is not None)

    def tearDown(self) -> None:
        self.wait_until(lambda: not self.window._tasks)
        self.document.commands.mark_clean()
        self.window.close()
        self.app.processEvents()
        self.temporary.cleanup()

    def wait_until(self, predicate, timeout: float = 5.0) -> None:
        deadline = time.monotonic()+timeout
        while not predicate() and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.005)
        self.assertTrue(predicate(), "Qt background operation did not finish")

    def test_shared_mixed_material_edit_undo_redo_and_safe_reopen(self) -> None:
        surfaces = self.document.entities(EntityKind.SURFACE)[:2]
        ids = [entity.ref.entity_id for entity in surfaces]
        before = [entity.properties["idmat"].value for entity in surfaces]
        self.document.selection.set([entity.ref for entity in surfaces])
        self.assertEqual(self.window.inspector_title.text(), "2 selected objects")
        self.assertEqual(len(self.window.outliner.selectedItems()), 2)
        self.assertEqual(self.window.viewport.selected_ids, set(ids))
        self.assertIn("Mixed", self.window.material_combo.itemText(0))
        target = next(material for material in self.document.materials()
                      if material.native_key not in {str(value) for value in before})
        self.assertTrue(self.window.assign_selected_material(target.ref.entity_id))
        self.assertEqual([self.document.entity(identity).properties["idmat"].value for identity in ids],
                         [target.native_key]*2)
        self.assertIn("2", self.document.commands.undo_label)
        self.window._undo()
        self.assertEqual([self.document.entity(identity).properties["idmat"].value for identity in ids], before)
        self.window._redo()
        output = Path(self.temporary.name)/"upgraded.proj"
        self.assertTrue(self.window.save_copy(output))
        reopened = ProjectDocument.open(output)
        self.assertEqual(reopened.project_id, self.document.project_id)
        self.assertEqual(reopened.scenario_id, self.document.scenario_id)
        self.assertEqual([reopened.entity(identity).properties["idmat"].value for identity in ids],
                         [target.native_key]*2)
        self.assertFalse(self.document.dirty)
        self.assertNotEqual(output, PROJECT)

    def test_typed_bulk_coordinates_reject_nonfinite_without_partial_edit(self) -> None:
        receivers = self.document.entities(EntityKind.POINT_RECEIVER)
        self.assertEqual(len(receivers), 2)
        ids = [entity.ref.entity_id for entity in receivers]
        self.document.selection.set([entity.ref for entity in receivers])
        row = next(row for row, spec in self.window._inspector_keys.items() if spec.key == "position.x")
        self.window.property_table.item(row, 1).setText("2.75")
        self.assertEqual([self.document.entity(identity).properties["position.x"].value for identity in ids], [2.75, 2.75])
        undo_label = self.document.commands.undo_label
        self.window.property_table.item(row, 1).setText("nan")
        self.assertEqual([self.document.entity(identity).properties["position.x"].value for identity in ids], [2.75, 2.75])
        self.assertEqual(self.document.commands.undo_label, undo_label)
        self.assertTrue(self.window.inspector_issue.text())

    def test_real_mesh_pick_updates_the_authoritative_selection(self) -> None:
        viewport = self.window.viewport
        self.assertEqual(len(viewport.geometry_data.faces), 12)
        viewport.set_view("top")
        candidates = []
        for face in viewport.geometry_data.faces:
            positions = [viewport.geometry_data.vertices[index] for index in face.vertices]
            centroid = tuple(sum(point[axis] for point in positions)/3 for axis in range(3))
            point, _depth = viewport.project_point(centroid)
            picked = viewport.pick_entity_at(point)
            if picked:
                candidates.append((point, picked))
        self.assertTrue(candidates)
        point, expected = candidates[0]
        QTest.mouseClick(viewport, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                         QPoint(round(point.x()), round(point.y())))
        self.assertEqual([ref.entity_id for ref in self.document.selection.items], [expected])
        self.assertTrue(self.window._entity_items[expected].isSelected())

    def test_catalog_table_plot_and_column_query_use_one_dataset(self) -> None:
        self.assertTrue(self.window._result_items)
        identity, item = next(iter(self.window._result_items.items()))
        self.window.workspaces.setCurrentIndex(2)
        self.window.result_catalog_tree.setCurrentItem(item)
        self.wait_until(lambda: self.window.result_query.dataset is not None)
        dataset = self.window.result_query.dataset
        self.assertEqual(self.window.result_query.query.dataset_id, identity)
        self.assertIs(self.window.result_table_model.dataset, dataset)
        self.assertEqual(self.window.curve_plot.columns, dataset.columns)
        expected = self.window.catalog.load(identity)
        self.assertEqual(dataset.columns, expected.columns)
        self.assertIn("unknown", self.window.context_view.text())
        self.assertGreater(self.window.result_column_combo.count(), 1)
        self.window._result_column_changed(1)
        self.assertIsNotNone(self.window.result_query.query.quantity_id)
        self.assertEqual(self.window.curve_plot.columns, self.window.result_table_model.columns)
        self.assertIs(self.window.result_query.dataset, dataset)
        self.assertLessEqual(len(self.window.result_table_model.columns), len(dataset.columns))

    def test_a_late_external_result_load_cannot_replace_a_newer_path(self) -> None:
        from isimpa_workbench import results
        source = next(entry.path for entry in self.window.catalog.entries if entry.kind == "table")
        earlier = Path(self.temporary.name)/"earlier.gabe"
        later = Path(self.temporary.name)/"later.gabe"
        earlier.write_bytes(source.read_bytes())
        later.write_bytes(source.read_bytes())
        entered, release = threading.Event(), threading.Event()
        original = results.read_gabe
        def delayed(path, run_id="historical", **kwargs):
            if Path(path) == earlier:
                entered.set()
                release.wait(3)
            return original(path, run_id, **kwargs)
        with patch.object(results, "read_gabe", delayed):
            self.window.open_result(earlier)
            self.assertTrue(entered.wait(2))
            self.window.open_result(later)
            self.wait_until(lambda: self.window.result_query.dataset is not None)
            self.assertEqual(self.window.result_query.dataset.path, later)
            release.set()
            self.wait_until(lambda: not self.window._tasks)
            self.assertEqual(self.window.result_query.dataset.path, later)
            self.assertIn("later.gabe", self.window.context_view.text())

    def test_real_ctr_open_edit_run_read_save_reopen_keeps_event_loop_live(self) -> None:
        from isimpa_workbench.contracts import JobState, TERMINAL_STATES
        executable = ROOT / "build/legacy/src/ctr/classicalTheory"
        if not executable.is_file():
            self.skipTest("Native TCR executable has not been built")
        surfaces = self.document.entities(EntityKind.SURFACE)[:2]
        ids = [entity.ref.entity_id for entity in surfaces]
        self.document.selection.set([entity.ref for entity in surfaces])
        target = next(material for material in self.document.materials()
                      if material.native_key not in {str(entity.properties["idmat"].value) for entity in surfaces})
        self.assertTrue(self.window.assign_selected_material(target.ref.entity_id))
        self.window._undo()
        self.window._redo()
        self.window.workspaces.setCurrentIndex(1)
        self.window.engine_path.setText(str(executable))
        self.window.run_storage.setText(str(Path(self.temporary.name)/"runs"))
        heartbeats = []
        timer = QTimer()
        timer.setInterval(10)
        timer.timeout.connect(lambda: heartbeats.append(time.monotonic()))
        timer.start()
        self.window.queue_run()
        self.assertTrue(self.window._preparing)
        self.assertFalse(self.window.property_table.isEnabled())
        self.wait_until(lambda: bool(self.window._snapshots) and not self.window._preparing, 30)
        run_id, snapshot = next(iter(self.window._snapshots.items()))
        self.wait_until(lambda: self.window.supervisor.state(run_id) in TERMINAL_STATES, 30)
        self.wait_until(lambda: self.window._active_run_id is None and not self.window._tasks, 30)
        timer.stop()
        self.assertGreater(len(heartbeats), 1)
        self.assertEqual(self.window.supervisor.state(run_id), JobState.SUCCEEDED,
                         self.window.run_status.text())
        self.assertTrue((snapshot.directory/"logs").is_dir())
        entry = next(entry for entry in self.window.catalog.entries
                     if entry.run_id == run_id and entry.kind == "table")
        self.window.workspaces.setCurrentIndex(2)
        self.window.result_catalog_tree.setCurrentItem(self.window._result_items[entry.dataset_id])
        self.wait_until(lambda: self.window.result_query.dataset is not None)
        self.assertEqual(self.window.result_query.dataset.run_id, run_id)
        self.assertGreater(self.window.result_table_model.rowCount(), 0)
        saved = Path(self.temporary.name)/"full-loop.proj"
        self.assertTrue(self.window.save_copy(saved))
        reopened = ProjectDocument.open(saved)
        self.assertEqual([reopened.entity(identity).properties["idmat"].value for identity in ids],
                         [target.native_key]*2)
        self.assertEqual(reopened.project_id, snapshot.project_id)

    def test_keyboard_search_edit_undo_and_workspace_focus(self) -> None:
        self.window.activateWindow()
        self.window.workspaces.setFocus()
        self.app.processEvents()
        QTest.keyClick(self.window, Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier)
        self.assertIs(self.app.focusWidget(), self.window.search)
        # In particular, the viewport's F shortcut must not swallow this text.
        QTest.keyClicks(self.window.search, "floor")
        self.assertEqual(self.window.search.text(), "floor")
        QTest.keyClick(self.window.search, Qt.Key.Key_Return)
        self.assertEqual([entity.label for entity in self.window._selected_entities()], ["Floor"])
        QTest.keyClick(self.window, Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier)
        QTest.keyClicks(self.window.search, "Receiver 1")
        QTest.keyClick(self.window.search, Qt.Key.Key_Return)
        self.assertEqual([entity.label for entity in self.window._selected_entities()], ["Receiver 1"])
        before = self.window._selected_entities()[0].properties["position.x"].value
        QTest.keyClick(self.window.outliner, Qt.Key.Key_Return)
        self.assertIs(self.app.focusWidget(), self.window.property_table)
        self.assertEqual(self.window._inspector_keys[0].key, "position.x")
        QTest.keyClick(self.window.property_table, Qt.Key.Key_F2)
        editor = self.app.focusWidget()
        QTest.keyClick(editor, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        QTest.keyClicks(editor, "2.75")
        QTest.keyClick(editor, Qt.Key.Key_Return)
        self.app.processEvents()
        self.assertEqual(self.window._selected_entities()[0].properties["position.x"].value, 2.75)
        QTest.keyClick(self.window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.app.processEvents()
        self.assertEqual(self.window._selected_entities()[0].properties["position.x"].value, before)
        QTest.keyClick(self.window, Qt.Key.Key_3, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.window.workspaces.currentIndex(), 2)
        self.window.workspaces.setFocus()
        focused = set()
        for _ in range(6):
            QTest.keyClick(self.window, Qt.Key.Key_F6)
            focused.add(self.app.focusWidget())
        self.assertIn(self.window.result_catalog_tree, focused)
        self.assertIn(self.window.result_table, focused)
        self.assertNotIn(self.window.property_table, focused)  # Hidden in Results.
        QTest.keyClick(self.window, Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier)
        QTest.keyClicks(self.window.search, "Receiver 1")
        QTest.keyClick(self.window.search, Qt.Key.Key_Return)
        self.wait_until(lambda: self.window.result_query.dataset is not None)
        self.assertGreater(self.window.result_table_model.rowCount(), 0)

    def test_appearance_preserves_mixed_values_and_persists_without_editing_model(self) -> None:
        surfaces = self.document.entities(EntityKind.SURFACE)[:2]
        self.document.selection.set([entity.ref for entity in surfaces])
        before_xml = self.document.project_xml()
        before_refs = self.document.selection.items
        initial_font_height = QFontMetrics(self.window.property_table.font()).height()
        self.window.set_theme("dark")
        self.window.set_density("compact")
        self.window.set_text_scale(1.5)
        self.app.processEvents()
        self.assertGreater(QFontMetrics(self.window.property_table.font()).height(), initial_font_height)
        self.assertEqual(self.document.project_xml(), before_xml)
        self.assertEqual(self.document.selection.items, before_refs)
        self.assertIn("Mixed", self.window.material_combo.itemText(0))
        self.assertFalse(self.document.dirty)
        palette = self.window.palette()
        def luminance(color):
            values = [color.redF(), color.greenF(), color.blueF()]
            linear = [value/12.92 if value <= .04045 else ((value+.055)/1.055)**2.4 for value in values]
            return sum(value*weight for value, weight in zip(linear, (.2126, .7152, .0722)))
        def contrast(a, b):
            lo, hi = sorted((luminance(a), luminance(b)))
            return (hi+.05)/(lo+.05)
        for theme in ("dark", "light"):
            self.window.set_theme(theme)
            palette = self.window.palette()
            self.assertGreaterEqual(contrast(palette.color(QPalette.ColorRole.Text), palette.color(QPalette.ColorRole.Base)), 4.5)
            self.assertGreaterEqual(contrast(palette.color(QPalette.ColorRole.HighlightedText), palette.color(QPalette.ColorRole.Highlight)), 4.5)
            row = next(row for row, spec in self.window._inspector_keys.items() if spec.key == "idmat")
            mixed_color = self.window.property_table.item(row, 1).foreground().color()
            self.assertGreaterEqual(contrast(mixed_color, palette.color(QPalette.ColorRole.Base)), 4.5)
        self.window.set_theme("dark")
        reopened_preferences = QSettings(str(Path(self.temporary.name)/"appearance.ini"), QSettings.Format.IniFormat)
        another = MainWindow(settings=reopened_preferences)
        self.assertEqual((another.theme, another.density, another.text_scale), ("dark", "compact", 1.5))
        another.close()
        self.window.resize(1280, 800)
        self.window.workspaces.setCurrentIndex(1)
        self.app.processEvents()
        scroll = self.window.pages.currentWidget()
        scroll.ensureWidgetVisible(self.window.queue_button)
        self.app.processEvents()
        self.assertTrue(self.window.queue_button.visibleRegion())
        self.assertLessEqual(self.window.width(), 1280)
        self.window.workspaces.setCurrentIndex(2)
        self.app.processEvents()
        results_scroll = self.window.pages.currentWidget()
        for region in (self.window.curve_plot, self.window.result_table):
            results_scroll.ensureWidgetVisible(region)
            self.app.processEvents()
            self.assertEqual(region.visibleRegion().boundingRect().height(), region.height())
        self.window.set_text_scale(1.0)
        self.window.set_density("comfortable")
        self.window.set_theme("system")

    def test_one_outstanding_run_and_matching_job_events_control_cancellation(self) -> None:
        from isimpa_workbench.contracts import JobEvent, JobState
        class ControlledSupervisor:
            def __init__(self):
                self.events = []
                self.cancelled = []
            def drain_events(self):
                events, self.events = self.events, []
                return events
            def cancel(self, run_id):
                self.cancelled.append(run_id)
            def close(self):
                pass
        supervisor = ControlledSupervisor()
        self.window.supervisor = supervisor
        self.window._job_states["active"] = JobState.RUNNING
        self.window._active_run_id = "active"
        self.window.cancel_button.setEnabled(True)
        self.window._refresh_context()
        self.assertFalse(self.window.queue_button.isEnabled())
        self.assertTrue(self.window.property_table.isEnabled())  # Editing after capture stays available.
        with patch("isimpa_workbench.execution.prepare_run") as preparation:
            self.window.queue_run()
            preparation.assert_not_called()
        self.window.cancel_run()
        self.assertEqual(supervisor.cancelled, ["active"])
        self.window.run_status.setText("Running active")
        supervisor.events = [JobEvent("older", JobState.FAILED, "old event")]
        self.window._poll_jobs()
        self.assertEqual(self.window.run_status.text(), "Running active")
        self.assertTrue(self.window.cancel_button.isEnabled())
        supervisor.events = [JobEvent("active", JobState.CANCELLED, "observed termination")]
        self.window._poll_jobs()
        self.assertFalse(self.window.cancel_button.isEnabled())
        self.assertTrue(self.window.queue_button.isEnabled())


if __name__ == "__main__":
    unittest.main()
