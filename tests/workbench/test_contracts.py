from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src/workbench"))
from isimpa_workbench.contracts import (CommandStack, EditCommand, EntityKind,
    EntityRef, SelectionModel, ValidationError, ValueState, shared_value)


class ApplicationContracts(unittest.TestCase):
    def test_undo_branch_cannot_accidentally_become_clean(self):
        state = []
        stack = CommandStack()
        stack.execute(EditCommand("Assign material", lambda: state.append(1), lambda: state.pop()))
        stack.mark_clean()
        stack.undo()
        stack.execute(EditCommand("Move receiver", lambda: state.append(2), lambda: state.pop()))
        self.assertEqual(state, [2])
        self.assertTrue(stack.dirty)
        self.assertEqual(stack.redo_label, "")
        stack.undo()
        stack.redo()
        self.assertTrue(stack.dirty)

    def test_failed_command_does_not_create_an_undo_entry(self):
        stack = CommandStack()
        def fail():
            raise ValidationError("Invalid material")
        with self.assertRaises(ValidationError):
            stack.execute(EditCommand("Invalid edit", fail, lambda: None))
        self.assertFalse(stack.dirty)
        self.assertEqual(stack.undo_label, "")

    def test_mixed_and_missing_remain_different_states(self):
        self.assertEqual(shared_value([1, 1]).value, 1)
        self.assertEqual(shared_value([1, 2]).state, ValueState.MIXED)
        self.assertEqual(shared_value([1, None]).state, ValueState.MISSING)

    def test_selection_deduplicates_and_rejects_cross_context(self):
        selection = SelectionModel("project", "baseline")
        ref = EntityRef("project", "baseline", "surface", EntityKind.SURFACE)
        selection.set([ref, ref])
        self.assertEqual(selection.items, (ref,))
        with self.assertRaises(ValidationError):
            selection.set([EntityRef("project", "alternative", "surface", EntityKind.SURFACE)])
        self.assertEqual(selection.items, (ref,))


if __name__ == "__main__":
    unittest.main()
