# 0051 — Full current UI audit with isolated agent workflows

Date: 2026-12-10 (Europe/Madrid).
Status: executed verification; failures and unavailable qualification remain open.

The user requested visual testing and editing through the complete current UI,
divided among agents. Three delegated reviewers and the coordinating agent
covered the 35 retained feature families / 246 child cases. A frozen production
build (`8a682ffa32a5c953e704277c0129e17ce546629f528bb6ac508d6c40c89b6f8d`)
and matching backend identity were used in isolated services and browser profiles.
The original user previews, source fixtures and product code were protected.
This audit makes no product-code correction and approves no feature removal.

The executed observations include actual UI input edits, geometry intake and
revision review, selection/navigation, source/receiver creation and imports,
materials and libraries, region/environment editing, real native SPPS/classical
calculations, typed results and playback, comparisons/reports and portable saves.
Controlled failure tests used newly created disposable runs: missing output
after a genuine native exit0, controller/process interruption, recovery and
active/terminal capture persistence. Installed engine binaries were unchanged.
Backend/source inspection supports these observations; it is not substituted
for a successful UI operation.

The audit records failures separately from working keyboard or alternate paths.
Examples include obstructed floating-material Apply/Discard, late spectrum reads
overwriting an edit, discarded polygon-coordinate drafts, uncaught invalid hole
JSON, tree keyboard focus loss, repeated map derivation failure, missing or
unusable retained-result viewers, and missing console export. Scene-fitting
preparation produced duplicate native meshing facets; disabling that fitting
removed the duplicate facets and permitted the calculation. An older renderer
session became unresponsive while the same inputs loaded in a fresh profile;
its precise app/browser cause remains an unresolved reliability concern.

A source-export control is a numerical correctness blocker. A three-band power
CSV exported only three source frequency rows into a 27-row native frequency
axis. The succeeded 1 kHz run recorded no energy. A UI-imported full-table
control with the same active 1 kHz 80 dB, directivity, positions, receiver, simulation
settings and seed recorded 72.44 dB. The native source reader allocates by supplied
row count and indexes by frequency position. The raw runs and invariant
comparison are retained. The successful control does not qualify every source
provider, frequency axis or engine, and no source-adapter fix is claimed here.

Safari automation created a session but later URL/title commands timed out;
there is no Safari UI pass. Physical input devices/monitors, installed OS
integration, missing external engines/plugins and broader exporter/scientific
qualification remain separate. A blocked or failed case remains required.
No human acceptance, complete A07/native parity or production task-state
promotion follows from this audit.

Exact final case accounting, confirmed findings, conditional limits and artifacts
are in [the verification gate](../gates/full-ui-20261210.json). The portable visual
review is `Native workflow review/Full UI review 2026-12-10/review.html`; original
agent evidence is under `web-prototype-v2/qa/full-ui-20261210/`.
