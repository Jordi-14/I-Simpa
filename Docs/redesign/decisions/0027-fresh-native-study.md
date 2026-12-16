# Decision 0027 — Fresh preparation, live acoustic inputs and native results

Date: 2026-12-01 (Europe/Madrid). Status: connected and exercised on this Mac.
This extends Decision 0026; it does not close scientific, legacy-GUI, A07 or
four-platform acceptance gates.

## One workbench and one authority

The user requested all three next steps together: fresh meshing, real input
editing, and actual responses/maps/room parameters. The later clarification was
that the native UI must retain the approved HTML workbench design. The initial
minimal native shell was a technical shortcut, not an accepted replacement design.

The native path now uses the workbench menu/ribbon/status hierarchy, the same
navigation cube, shared panel/float/window implementation, a selection worksheet,
and the shared energy-response chart used by the illustrative frontend. Project
structure, Properties and Edit selection retain distinct roles. Native results
have captured-run/domain/receiver/band controls and detachable Result details.
Unconnected prototype commands are not made functional with dummy native data.
Complete native binding of every designed command remains part of A05/A07 work.

Python's XML document remains authoritative. The bridge adds `entity.update`,
`material.clone` and `result.details` to wire v1 (19 operations). Both languages
validate the same schema and bootstrap matches its SHA-256 exactly; object reference kind/project/scenario is checked
against the actual document. Derived analyses identify their algorithm version.

## Current inputs → new mesh → SPPS

`fresh_preparation.py` exports the current geometry, material assignments and
coefficients, normalized source spectra/power/attenuation, source/receiver
positions, receiver definitions, environment and method settings. New runs never
require a historical SPPS config or archived mesh. The previous guarded exporter
remains available to regression tests and the provisional legacy candidate.

TetGen receives a new PLC and per-original-face boundary markers. Exact coincident
vertices are welded. Receiver area refinement bisects all incident triangles so
neighboring faces remain conforming; it does not move the acoustic surface. The
returned surface triangles keep their original acoustic face/material/receiver
association and winding. Native `.cbin`/`.mbin` files contain explicit fixed-width
fields, tetrahedron face neighbors and material/receiver markers. Air-region IDs
are not confused with fitting-zone IDs. Original geometry is retained unchanged.

The existing mesh quality, volume and receiver-area settings are read from the
project and recorded. Arbitrary mesher argument strings, active fitting zones,
special acoustic volumes and directivity balloons fail explicitly until their
adapters exist. A stored scene-repair flag does not authorize silently replacing
geometry; an invalid PLC needs reviewed correction. Fresh meshing currently runs
before SPPS enters the observed engine queue, with logs and a 120-second limit;
preparation-stage cancellation remains a lifecycle improvement.

## Atomic acoustic edits and persistence

Project material absorption/scattering/reflection-law rows can be edited. A
library definition must first be copied into the project's user-material database;
its original remains unchanged. The coefficient editor retains explicit sparse
interpolation with nearest-end holding. Transmission/absorption coupling is checked.

Source position, global Lw, band attenuation, delay, activation and supported
directivity/aiming reach native export. Coupled per-band/global spectrum values
are updated as one command, following the native referenced-spectrum normalization.
Point receiver coordinates retain their orientation relationship. Existing native
plane vertices/resolution/activation also export from current values.

Random/Energetic mode, particle extinction, receiver radius, particles, response
window, time step, seed and surface quantity are exposed. A response window is
the tracking limit after emission, not a continuous source duration. Applied edits
and configuration changes survive separate-copy save and a fresh-service reopen.
Editors use explicit Apply; full draft/recovery and creation/import parity are
separate remaining work, not implied by these controls.

## Units, maps and derived quantities

The point `.recp` values are the native `energy_sum × rho*c/receiverVolume` bin
contributions in **Pa²**. Integrating the recorded response for steady-state SPL
means summing these contributions and applying `10 log10(sum / (20 µPa)²)`;
there is no additional time-step multiplier. This follows `sppsInitialisation`,
`BaseReportManager::SauveRecepteurPonctuel` and the existing result conventions.
It does not reconstruct a signed pressure waveform or audio.

Surface `.csbin` data carries actual receiver triangles and values. Intensity mode
retains W/m² with a 10⁻¹² W/m² reference. Native SPL mode applies its existing
`I0/P0² × rho*c` factor; the adapter reverses the reference normalization to Pa²
before displaying dB re 20 µPa. Data is declared calibrated by this code path and
checked against an analytical direct-field control; no measurement certification
or universal scientific qualification is asserted.

Maps use native triangles, including actual boundaries, in Plan/XY or 3D with
captured mesh context. No spatial values or edge cells are invented. Invalid native
values remain masked; degenerate historical map geometry is explicitly unavailable
and its raw file is preserved. Native point curves remain independently readable.

Schroeder integration, EDT (0 to −10 dB), T20 (−5 to −25 dB), T30 (−5 to −35 dB),
C50 and C80 use the recorded bins. Fit details, R², unavailable reasons, finite
window and sampling warnings accompany values. The intervals follow NF EN ISO
3382-1 definitions; the minimum samples, fit linearity, sampled-tail margin and
truncation checks are conservative software guards, not claimed standard limits.
Clarity uses the first recorded bin as onset; direct arrival is not independently
identified. Multi-source combined responses are labelled accordingly.

Zero-energy bins form gaps in the energy trace, rather than a false −80 dB tail.
The shared chart provides full/early windows, explicit bounds, hover, pan and pinch.
Absolute and relative scales are explicit. Spectra/CSV come from the same verified
captured buffers. Library, method and result provenance survives native copy/reopen.

## Native defects found by the larger workflow

1. Float32 plane-distance rounding could reject an interior source on a shared
   tetrahedron face and then dereference its missing tetrahedron. Source/receiver
   localization now uses the existing epsilon; invalid positions fail explicitly.
2. Surface SPL's `cos(acos(dot/lengths))` could yield NaN near normal incidence.
   A bounded direct incidence cosine removes that numerical failure; cut-grid edge
   indices are bounded as well.
3. Surface exporters copied an LP64 `ivec3` into three int32 file fields. Explicit
   coordinate assignments now preserve valid triangle indices on this host.
   Format versions stay unchanged. These fixes need the remaining platform lanes.

Evidence, launch instructions, limitations and real saved studies are in
[fresh-native-study.md](../fresh-native-study.md) and its evidence gate.
