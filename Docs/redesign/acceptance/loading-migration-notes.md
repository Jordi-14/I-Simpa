# Loading beta migration notes

Existing `.proj` and `.isimpa` files use the same Open command. Keep the saved
master and use Save As for an independent working copy.

Archived runs appear in history when the project opens. Their data is decoded
when you inspect a run, comparison, report or saved dataset reference. The first
inspection has loading feedback. Later inspection uses cached results. Saving
before inspection retains the raw captures and their original identities.

The input and output checksums retain their verification. Corrupt recovered
outputs keep a failed-reader state. A completed run whose dataset identities
were never adopted is resolved during recovery so its results stay selectable.

This phase changes loading and snapshot handling. Its numerical checks use
matching frozen inputs and meshes. The upstream native source reference is the
verified I-Simpa 1.4 snapshot at commit
`929a5c8e5f590b189f29155faeff8670f3699479`, compiled locally with pinned build
dependencies. Omnidirectional SPPS and classical controls match exactly.
The directed theatre control includes established directivity-pole corrections;
a diagnostic upstream build with those corrections reproduces current values.

The legacy source inventory retains 35 workflow families. The ten dynamic declarations are nine property-factory definitions and one
localized band-sum command. Extension runtime compatibility keeps its acceptance
criteria. The legacy corpus
opens ten projects, with exact tutorial/Industrial round trips. Fresh calculation
availability follows the geometry and method prerequisites reported by the app.
Physical multi-display transitions, clean-machine installation, screen-reader
assessment and representative-user observations remain pending.
