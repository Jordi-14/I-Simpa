"""Project-integrity acceptance tests using shipped legacy studies."""
from __future__ import annotations

from dataclasses import replace
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

from isimpa_workbench.contracts import EntityKind, EntityRef, ValidationError, ValueState
from isimpa_workbench.legacy_geometry import associate_face_groups, read_face_group, read_scene_mesh
from isimpa_workbench.model import NS, ProjectDocument

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "src/isimpa/resources/doc"
TUTORIAL = CORPUS / "tutorial/tutorial 1/tutorial_1.proj"
INDUSTRIAL = CORPUS / "tutorial/tutorial 3/Industrial.proj"


def semantic(node: ET.Element):
    return (node.tag, tuple(sorted((key, value) for key, value in node.attrib.items()
                                  if not key.startswith("{" + NS + "}"))),
            (node.text or "").strip(), tuple(semantic(child) for child in node))


class ProjectModelTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary.name)
        self.document = ProjectDocument.open(TUTORIAL)

    def tearDown(self):
        self.temporary.cleanup()

    def archive(self, name: str, transform=None, extra: dict[str, bytes] | None = None) -> Path:
        path = self.directory / name
        with zipfile.ZipFile(TUTORIAL) as source, zipfile.ZipFile(path, "w") as destination:
            for info in source.infolist():
                data = source.read(info)
                if info.filename == self.document.project_xml_member and transform:
                    data = transform(data)
                destination.writestr(info, data)
            for member, data in (extra or {}).items():
                destination.writestr(member, data)
        return path

    def test_migration_preserves_scientific_xml_and_raw_assets(self):
        document = self.document
        self.assertEqual(semantic(ET.fromstring(document.original_project_xml())), semantic(document.root))
        with zipfile.ZipFile(TUTORIAL) as archive:
            current = document.archive_members()
            for name in archive.namelist():
                if name != document.project_xml_member:
                    self.assertEqual(current[name], archive.read(name), name)
        self.assertFalse(document.dirty)

    def test_persistent_context_ids_survive_save_reopen(self):
        document = self.document
        before = [(entity.ref, entity.native_key) for entity in document.entities()]
        upgraded = document.save_copy(self.directory / "upgraded.proj")
        reopened = ProjectDocument.open(upgraded)
        self.assertEqual(before, [(entity.ref, entity.native_key) for entity in reopened.entities()])
        self.assertEqual(document.project_id, reopened.project_id)
        self.assertEqual(document.scenario_id, reopened.scenario_id)
        self.assertFalse(reopened.dirty)
        self.assertNotEqual(before[0][0].entity_id, before[0][1])

    def test_repeat_legacy_import_has_same_identity_mapping(self):
        reopened = ProjectDocument.open(TUTORIAL)
        self.assertEqual([e.ref for e in self.document.entities()], [e.ref for e in reopened.entities()])

    def test_future_legacy_application_version_is_read_only_without_schema_marker(self):
        future = self.archive("future-legacy.proj", lambda data: data.replace(b'appversion="1.3.4"', b'appversion="2.0.0"', 1))
        document = ProjectDocument.open(future)
        self.assertTrue(document.read_only)
        self.assertIn("newer", document.read_only_reason)
        self.assertEqual(document.project_xml(), document.original_project_xml())
        with self.assertRaises(ValidationError):
            document.save_copy(self.directory / "unsafe.proj")

    def test_material_bulk_edit_mixed_undo_and_redo(self):
        document = self.document
        surfaces = document.entities(EntityKind.SURFACE)
        ids = [surface.ref.entity_id for surface in surfaces]
        before = [surface.properties["idmat"].value for surface in surfaces]
        self.assertEqual(document.mixed_value(ids, "idmat").state, ValueState.MIXED)
        material = next(m for m in document.materials() if m.native_key == "24")
        document.assign_material(ids, material.ref)
        self.assertEqual(document.mixed_value(ids, "idmat").value, "24")
        self.assertEqual(document.commands.undo_label, "Assign material to 3 surfaces")
        self.assertTrue(document.dirty)
        document.commands.undo()
        self.assertEqual(before, [document.entity(i).properties["idmat"].value for i in ids])
        self.assertFalse(document.dirty)
        document.commands.redo()
        self.assertEqual(document.mixed_value(ids, "idmat").value, "24")

    def test_bulk_validation_is_atomic(self):
        document = self.document
        surface = document.entities(EntityKind.SURFACE)[0]
        source = document.entities(EntityKind.SOURCE)[0]
        before = document.project_xml()
        with self.assertRaises(ValidationError):
            document.assign_material([surface.ref, source.ref], "24")
        self.assertEqual(before, document.project_xml())
        self.assertFalse(document.dirty)
        with self.assertRaises(ValidationError):
            document.set_property([source.ref, surface.ref], "position.x", 3)
        self.assertEqual(before, document.project_xml())

    def test_missing_material_cannot_be_assigned(self):
        before = self.document.project_xml()
        surface = self.document.entities(EntityKind.SURFACE)[0]
        with self.assertRaises(ValidationError):
            self.document.assign_material([surface.ref], "not-a-material")
        self.assertEqual(before, self.document.project_xml())

    def test_typed_edits_validate_bounds_finiteness_and_choices(self):
        document = self.document
        source = document.entities(EntityKind.SOURCE)[0]
        original = document.project_xml()
        for value in (float("nan"), float("inf"), "bad", True):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                document.set_property([source.ref], "position.x", value)
        with self.assertRaises(ValidationError):
            document.set_property([source.ref], "delay", -1)
        with self.assertRaises(ValidationError):
            document.set_property([source.ref], "directivite", "999")
        with self.assertRaises(ValidationError):
            document.set_property([source.ref], "enable", "sometimes")
        self.assertEqual(original, document.project_xml())
        document.set_property([source.ref], "position.x", "3,25")
        self.assertEqual(document.entity(source.ref).properties["position.x"].value, 3.25)
        self.assertEqual(document.entity(source.ref).properties["position.x"].spec.unit, "m")

    def test_receiver_position_and_direction_are_one_atomic_intention(self):
        document = self.document
        receiver = document.entities(EntityKind.POINT_RECEIVER)[0]
        before = document.project_xml()
        document.set_property([receiver.ref], "position.x", 2)
        values = document.entity(receiver.ref).properties
        vector = [values[key].value for key in ("u", "v", "w")]
        length = math.sqrt(2 ** 2 + 1 ** 2 + 1.8 ** 2)
        for actual, expected in zip(vector, (-2 / length, -1 / length, -1.8 / length)):
            self.assertAlmostEqual(actual, expected)
        self.assertAlmostEqual(sum(value * value for value in vector), 1)
        document.commands.undo()
        self.assertEqual(document.project_xml(), before)

    def test_library_and_unvalidated_coupled_spectra_are_readonly(self):
        material = self.document.materials()[0]
        self.assertEqual(next(iter(material.properties.values())).provenance, "application library")
        key = next(iter(material.properties))
        with self.assertRaises(ValidationError):
            self.document.set_property([material.ref], key, 0.5)
        source = self.document.entities(EntityKind.SOURCE)[0]
        with self.assertRaises(ValidationError):
            self.document.set_property([source.ref], "spectrum.500.att", 5)

    def test_selection_rejects_other_contexts(self):
        surface = self.document.entities(EntityKind.SURFACE)[0]
        changes = []
        self.document.selection.changed.subscribe(changes.append)
        self.document.selection.set([surface.ref, surface.ref])
        self.assertEqual(self.document.selection.items, (surface.ref,))
        self.document.selection.set([surface.ref])
        self.assertEqual(len(changes), 1)
        other = replace(surface.ref, scenario_id="different")
        with self.assertRaises(ValidationError):
            self.document.selection.set([other])
        with self.assertRaises(ValidationError):
            self.document.set_property([other], "idmat", "24")

    def test_selection_rejects_missing_entities_and_wrong_kinds_atomically(self):
        surface = self.document.entities(EntityKind.SURFACE)[0]
        self.document.selection.set([surface.ref])
        for ref in (replace(surface.ref, entity_id="nonexistent"),
                    replace(surface.ref, kind=EntityKind.SOURCE)):
            with self.subTest(ref=ref), self.assertRaises(ValidationError):
                self.document.selection.set([surface.ref, ref])
            self.assertEqual(self.document.selection.items, (surface.ref,))

    def test_upgraded_archive_freezes_library_materials_spectra_and_directivity_assets(self):
        document = self.document
        library = ROOT / "src/isimpa/resources/appconst.xml"
        original_xml = library.read_bytes()
        original_materials = [(m.ref, m.native_key,
                               {key: value.value for key, value in m.properties.items()})
                              for m in document.materials()]
        upgraded = document.save_copy(self.directory / "captured-library.proj")
        other_resources = self.directory / "other-resources"
        other_resources.mkdir()
        # A different installation must not silently redefine this project's library IDs.
        (other_resources / "appconst.xml").write_bytes(b"<configuration><appmaterials/></configuration>")
        reopened = ProjectDocument.open(upgraded, resource_path=other_resources)
        self.assertEqual(reopened.application_library_xml(), original_xml)
        self.assertEqual(original_materials,
                         [(m.ref, m.native_key, {key: value.value for key, value in m.properties.items()})
                          for m in reopened.materials()])
        record = reopened.migration_report["application_library"]
        self.assertEqual(record["sha256"], hashlib.sha256(original_xml).hexdigest())
        self.assertEqual(record["status"], "captured")
        self.assertIn(b"<appspectrums>", reopened.application_library_xml())
        self.assertIn(b"<appdirectivities>", reopened.application_library_xml())
        for filename in ("speaker-test1.txt", "speaker-test2.txt", "speaker-test3.txt"):
            expected = (library.parent / "Directivities" / filename).read_bytes()
            self.assertEqual(reopened.application_asset("Directivities/" + filename), expected)

    def test_missing_library_is_explicit_and_never_substituted_on_reopen(self):
        empty = self.directory / "missing-resources"
        empty.mkdir()
        document = ProjectDocument.open(TUTORIAL, resource_path=empty)
        self.assertEqual(document.materials(), [])
        self.assertIsNone(document.application_library_xml())
        self.assertTrue(document.warnings)
        upgraded = document.save_copy(self.directory / "unavailable-library.proj")
        # Default shipped resources are available here, but were not the captured evidence.
        reopened = ProjectDocument.open(upgraded)
        self.assertEqual(reopened.materials(), [])
        self.assertIsNone(reopened.application_library_xml())
        self.assertEqual(reopened.migration_report["application_library"]["status"], "unavailable")
        self.assertTrue(any("not been substituted" in warning for warning in reopened.warnings))

    def test_modified_or_missing_embedded_library_evidence_is_rejected(self):
        document = self.document
        captured = document.save_copy(self.directory / "captured.proj")
        members = document.archive_members()
        library_member = document.base_prefix + "workbench/application-library.xml"
        directivity_member = document.base_prefix + "workbench/application-assets/Directivities/speaker-test1.txt"
        for member, replacement in ((library_member, b"<configuration/>"),
                                    (library_member, None),
                                    (directivity_member, b"modified directivity")):
            changed = self.directory / "tampered.proj"
            with zipfile.ZipFile(captured) as archive, zipfile.ZipFile(changed, "w") as out:
                for info in archive.infolist():
                    if info.filename == member:
                        if replacement is not None:
                            out.writestr(info, replacement)
                    else:
                        out.writestr(info, archive.read(info))
            with self.subTest(member=member, replacement=replacement), self.assertRaises(ValidationError):
                ProjectDocument.open(changed)

    def test_unresolved_declared_directivity_stays_unavailable(self):
        resource = self.directory / "resources"
        resource.mkdir()
        library = b'<configuration><appdirectivities><directivities iddirectivity="1"><p name="file" value="absent.txt"/></directivities></appdirectivities><appspectrums/></configuration>'
        (resource / "appconst.xml").write_bytes(library)
        document = ProjectDocument.open(TUTORIAL, resource_path=resource)
        self.assertEqual(document.application_library_xml(), library)
        record, = document.migration_report["application_library"]["assets"]
        self.assertEqual(record["status"], "unavailable")
        with self.assertRaises(KeyError):
            document.application_asset("Directivities/absent.txt")
        path = document.save_copy(self.directory / "unresolved.proj")
        reopened = ProjectDocument.open(path)
        self.assertEqual(reopened.migration_report["application_library"]["assets"][0]["status"], "unavailable")

    def test_original_is_protected_including_hardlinks(self):
        original = self.archive("original.proj")
        document = ProjectDocument.open(original)
        digest = hashlib.sha256(original.read_bytes()).digest()
        with self.assertRaises(ValidationError):
            document.save_copy(original)
        alias = self.directory / "alias.proj"
        alias.hardlink_to(original)
        with self.assertRaises(ValidationError):
            document.write_recovery(alias)
        self.assertEqual(hashlib.sha256(original.read_bytes()).digest(), digest)
        upgraded = document.save_copy(self.directory / "upgraded.proj")
        reopened = ProjectDocument.open(upgraded)
        with self.assertRaises(ValidationError):
            reopened.save_copy(original)
        # The writable upgraded copy remains saveable after reopening.
        reopened.save_copy(upgraded)

    def test_failed_atomic_replace_preserves_old_destination_and_dirty_state(self):
        document = self.document
        destination = self.directory / "upgraded.proj"
        document.save_copy(destination)
        previous = destination.read_bytes()
        source = document.entities(EntityKind.SOURCE)[0]
        document.set_property([source.ref], "position.x", 4)
        with patch("isimpa_workbench.model.os.replace", side_effect=OSError("simulated interruption")):
            with self.assertRaises(OSError):
                document.save_copy(destination)
        self.assertTrue(document.dirty)
        self.assertEqual(destination.read_bytes(), previous)
        self.assertEqual(list(self.directory.glob("*.tmp")), [])

    def test_recovery_preserves_unsaved_edit_and_save_context(self):
        document = self.document
        source = document.entities(EntityKind.SOURCE)[0]
        document.set_property([source.ref], "position.x", 4)
        recovery = document.write_recovery(self.directory / "recovery.proj")
        self.assertTrue(document.dirty)
        self.assertIsNone(document.saved_path)
        restored = ProjectDocument.open(recovery)
        self.assertTrue(restored.dirty)
        self.assertEqual(restored.entity(source.ref).properties["position.x"].value, 4)
        restored.save_copy(self.directory / "restored.proj")
        self.assertFalse(restored.dirty)
        with zipfile.ZipFile(self.directory / "restored.proj") as archive:
            self.assertNotIn(document.base_prefix + "workbench/recovery.json", archive.namelist())

    def test_unknown_extensions_comments_and_assets_survive_roundtrip(self):
        def insert(data):
            root = ET.fromstring(data)
            extension = ET.SubElement(root, "future_extension", {"eid": "9999", "wxid": "123456", "custom": "keep"})
            ET.SubElement(extension, "opaque", {"unit": "furlong"}).text = "untouched"
            extension.append(ET.Comment("preserved extension comment"))
            return ET.tostring(root, encoding="utf-8")
        path = self.archive("extension.proj", insert, {"instance2/assets/opaque.data": b"\x00\xffunknown"})
        document = ProjectDocument.open(path)
        upgraded = document.save_copy(self.directory / "roundtrip.proj")
        reopened = ProjectDocument.open(upgraded)
        self.assertEqual(semantic(document.root), semantic(reopened.root))
        self.assertEqual(reopened.member("assets/opaque.data"), b"\x00\xffunknown")
        self.assertIn(b"preserved extension comment", reopened.project_xml())

    def namespace_archive(self, name, declarations, extension):
        def insert(data):
            # Keep lexical declarations that ElementTree itself would discard
            # while constructing a fixture containing QName-valued data.
            return data.replace(b"<projet ", b"<projet " + declarations + b" ", 1).replace(
                b"</projet>", extension + b"</projet>")
        return self.archive(name, insert)

    def test_QName_only_extension_namespace_declarations_survive(self):
        path = self.namespace_archive(
            "qname.proj",
            b'xmlns:ext="urn:unknown:types" xmlns:alias="urn:unknown:types" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"',
            b'<unknown_extension xsi:type="ext:Thing" companion="alias:Other">ext:Value</unknown_extension>')
        document = ProjectDocument.open(path)
        self.assertFalse(document.read_only)
        registry_before = ET._namespace_map.copy()
        upgraded = document.save_copy(self.directory / "qname-upgraded.proj")
        self.assertEqual(registry_before, ET._namespace_map)
        reopened = ProjectDocument.open(upgraded)
        declarations = dict(value for event, value in ET.iterparse(
            BytesIO(reopened.project_xml()), events=("start-ns",)))
        self.assertEqual(declarations["ext"], "urn:unknown:types")
        self.assertEqual(declarations["alias"], "urn:unknown:types")
        node = reopened.root.find("unknown_extension")
        self.assertEqual(node.get("{http://www.w3.org/2001/XMLSchema-instance}type"), "ext:Thing")
        self.assertEqual(node.get("companion"), "alias:Other")
        self.assertEqual(node.text, "ext:Value")

    def test_original_ns0_prefix_cannot_collide_with_serializer_generated_prefix(self):
        path = self.namespace_archive(
            "reserved-prefix.proj",
            b'xmlns:ns0="urn:qname:types" xmlns:used="urn:actual:tags" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"',
            b'<used:extension xsi:type="ns0:Thing"/>')
        document = ProjectDocument.open(path)
        upgraded = document.save_copy(self.directory / "reserved-prefix-upgraded.proj")
        reopened = ProjectDocument.open(upgraded)
        declarations = dict(value for _, value in ET.iterparse(
            BytesIO(reopened.project_xml()), events=("start-ns",)))
        self.assertEqual(declarations["ns0"], "urn:qname:types")
        self.assertIsNotNone(reopened.root.find("{urn:actual:tags}extension"))
        self.assertEqual(semantic(document.root), semantic(reopened.root))

    def test_nested_namespace_scope_changes_and_wb_collisions_are_safely_readonly(self):
        cases = [
            (b'xmlns:ext="urn:root:types"',
             b'<unknown_extension xmlns:ext="urn:nested:types" type="ext:Thing"/>', "nested"),
            (b'', b'<unknown_extension xmlns:local="urn:local:types" type="local:Thing"/>', "nested"),
            (b'xmlns:wb="urn:extension:reserved"',
             b'<unknown_extension type="wb:Thing"/>', "wb"),
        ]
        for index, (declarations, extension, reason) in enumerate(cases):
            path = self.namespace_archive(f"scope-{index}.proj", declarations, extension)
            document = ProjectDocument.open(path)
            with self.subTest(reason=reason):
                self.assertTrue(document.read_only)
                self.assertIn(reason, document.read_only_reason)
                self.assertEqual(document.project_xml(), document.original_project_xml())
                source = document.entities(EntityKind.SOURCE)[0]
                with self.assertRaisesRegex(ValidationError, reason):
                    document.set_property([source.ref], "position.x", 5)
                with self.assertRaisesRegex(ValidationError, reason):
                    document.save_copy(self.directory / "would-corrupt.proj")

    def test_root_default_namespace_is_preserved_without_reinterpreting_names(self):
        path = self.namespace_archive(
            "default-namespace.proj", b'xmlns="urn:project:default" xmlns:t="urn:types"',
            b'<unknown_extension type="t:Thing">UnprefixedQName</unknown_extension>')
        document = ProjectDocument.open(path)
        self.assertFalse(document.read_only)
        upgraded = document.save_copy(self.directory / "default-upgraded.proj")
        reopened = ProjectDocument.open(upgraded)
        declarations = dict(value for _, value in ET.iterparse(
            BytesIO(reopened.project_xml()), events=("start-ns",)))
        self.assertEqual(declarations[""], "urn:project:default")
        self.assertEqual(semantic(document.root), semantic(reopened.root))

    def test_future_schema_is_readonly_and_not_downgraded(self):
        def future(data):
            root = ET.fromstring(data)
            root.set("{" + NS + "}schema_version", "999")
            return ET.tostring(root, encoding="utf-8")
        path = self.archive("future.proj", future)
        document = ProjectDocument.open(path)
        self.assertTrue(document.read_only)
        self.assertEqual(document.root.get("{" + NS + "}schema_version"), "999")
        source = document.entities(EntityKind.SOURCE)[0]
        with self.assertRaises(ValidationError):
            document.set_property([source.ref], "position.x", 5)
        with self.assertRaises(ValidationError):
            document.save_copy(self.directory / "downgraded.proj")
        with self.assertRaises(ValidationError):
            document.write_recovery(self.directory / "downgraded.proj")

    def test_archive_member_copies_do_not_mutate_authoritative_state(self):
        members = self.document.archive_members()
        members[self.document.project_xml_member] = b"not xml"
        members.clear()
        self.assertTrue(self.document.project_xml().startswith(b"<?xml"))

    def test_archive_paths_and_duplicate_documents_are_rejected(self):
        for name in ("../outside", "/absolute", "C:/absolute", "folder\\escape"):
            with self.subTest(name=name):
                path = self.directory / "unsafe.proj"
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr(name, b"bad")
                with self.assertRaises(ValidationError):
                    ProjectDocument.open(path)

    def test_every_shipped_project_opens_with_complete_surface_correspondence(self):
        projects = sorted(CORPUS.rglob("*.proj"))
        self.assertEqual(len(projects), 10)
        for path in projects:
            with self.subTest(project=path.name):
                document = ProjectDocument.open(path)
                geometry = document.geometry()
                self.assertTrue(geometry.vertices)
                self.assertTrue(geometry.faces)
                self.assertEqual(len(geometry.issues), 0)
                self.assertTrue(all(face.entity_id for face in geometry.faces))
        industrial = ProjectDocument.open(INDUSTRIAL)
        self.assertEqual(len(industrial.entities(EntityKind.FITTING_ZONE)), 2)

    def test_legacy_decimal_comma_survives_import_without_invented_values(self):
        document = ProjectDocument.open(INDUSTRIAL)
        receiver = document.entities(EntityKind.POINT_RECEIVER)[0]
        self.assertEqual(receiver.properties["position.x"].value, 9)
        self.assertIn(b'value="9,000000"', document.project_xml())
        self.assertEqual(document.mixed_value([receiver.ref], "missing").state, ValueState.MISSING)

    def test_original_coordinates_and_finfo_sizes(self):
        geometry = self.document.geometry()
        self.assertEqual(geometry.bounds, ((0, 0, 0), (6, 10, 3)))
        pairs = ((0, 1), (2, 3))
        for header in (struct.pack("<I", 2), struct.pack("<Q", 2)):
            self.assertEqual(read_face_group(header + b"".join(struct.pack("<ii", *p) for p in pairs)), pairs)
        with self.assertRaises(ValidationError):
            read_face_group(struct.pack("<I", 2) + struct.pack("<ii", 0, 1))

    def test_ambiguous_geometry_ownership_never_silently_inherits(self):
        geometry = read_scene_mesh(self.document.member("sceneMesh.bin"))
        pair = ((geometry.faces[0].group_index, geometry.faces[0].face_index),)
        matched = associate_face_groups(geometry, {"surface-a": pair, "surface-b": pair})
        self.assertIsNone(matched.faces[0].entity_id)
        self.assertIn("ambiguous", matched.issues[0])

    def test_truncated_and_cyclic_geometry_are_rejected(self):
        data = self.document.member("sceneMesh.bin")
        with self.assertRaises(ValidationError):
            read_scene_mesh(data[:30])
        corrupt = bytearray(data)
        struct.pack_into("<I", corrupt, 16, 8)
        with self.assertRaises(ValidationError):
            read_scene_mesh(bytes(corrupt))


if __name__ == "__main__":
    unittest.main()
