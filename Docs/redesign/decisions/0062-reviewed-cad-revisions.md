# Reviewed CAD revisions

Accepted implementation direction on 17 December 2026. Tracked by GitHub issue #11.

Update geometry stages the exact uploaded bytes, coordinate conversion and current document revision. The user sees the current and incoming models together, with linked cameras and selectable correspondences. The review identifies unchanged, changed, new, retired, split, merged and ambiguous surfaces. Applying a different file or a changed document requires a new preview.

Correspondence uses a source drawing fingerprint together with instance-qualified CAD handles. Duplicate or recycled identifiers require review. Physical boundaries provide the fallback, with a stated 0.01 mm tolerance independent of triangle order, diagonals and collinear seams. A boundary-distance check handles points on adjacent quantization bins. Names, groups and proximity supply context. Changed orientation and geometry require confirmation. Conflicting merges require an explicit material and a parent for the remaining acoustic settings.

The transaction retains original surface definitions, assets, previous geometry and the accepted review. Splits and merges record lineage and update saved selections. Existing sources, point receivers, material definitions, settings, independent receiving polygons, scenarios and captured runs stay associated with their existing identities. Geometry-dependent receivers and regions retain verified membership, accept explicit replacement surfaces, or remain visibly unresolved. Unresolved definitions block the calculations or mesh preparation that use them. Rebinding resolves that state and participates in Undo.

CAD receiving areas have a separate reviewed choice. Their displayed polygons can update matched CAD receivers while preserving their sampling and other settings. Keeping existing receiving areas is the default. Native acoustic groups stay user-owned when a CAD layer is renamed.

Apply is one transaction, including optional CAD receiving-area updates. Cancel and failed validation leave the document intact. An adapter failure restores the original XML, registries, geometry, assets and selection. Undo and Redo cover the whole update. The report and original source bytes survive `.isimpa` save/reopen. The required feature `reviewed-cad-revisions-v1` prevents readers with incomplete semantics from rewriting these studies.

The DXF reader uses ezdxf 1.4.5, MIT licensed, with exact runtime dependency versions and published wheel hashes. Supported ASCII content includes 3DFACE, closed 3D POLYLINE, polyface, MESH and nested or arrayed INSERT instances. The reader applies block transforms and records instance-qualified identities. Unsupported spatial content and external references receive actionable errors. Hidden boundary content and non-surface annotations are counted in Import details. Binary DXF requires an ASCII export. Source fingerprints must physically exist in the file. AutoCAD CRLF exports use universal newline decoding.

The dated gate records the actual AutoCAD version, input/output hashes, preservation checks, native runs, screenshots and remaining qualification. Scientific kernels retain their existing estimators. New geometry and sampling still require new captures.
