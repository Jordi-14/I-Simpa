# Loading performance and compatibility closeout

Approved on 17 December 2026. Tracked by issue #15, following PR #14.

Project opening registers archived jobs and their stable dataset identities.
Result decoding runs when a caller inspects a selected run, a cached dataset
identity, a comparison or a report. Successful decoding is cached per run.
Reader publication remains atomic and serialized by the service lock. A failed
reader retains its pending state for an explicit later inspection.

Retained output checksums are verified before recovered completion is exposed.
A completed calculation whose controller stopped before dataset adoption needs
immediate identity discovery so its results stay selectable. Active durable
runners receive a bounded startup-receipt wait, followed by the established
nonce, executable, request and process checks.

The Open command constructs one registered project snapshot. Checkpoint status
and additional recovery warnings are applied after persistence. Other command
paths retain their existing snapshot handling. The frontend shows project-open
status, and the Results workspace keeps its existing selected-run loading state.

Qualification uses the preserved worked theatre, original legacy corpus,
controlled earlier/current native engines and an upstream source reference.
The upstream tag is verified against the public repository. Native reference
sources remain exact; a minimal CMake entry reuses the pinned dependencies for
the local Intel build. Frozen-input comparisons hold geometry, mesh, settings
and seed constant. Numerical differences receive explicit controls and provenance.

Local verification follows Decision 0064. Physical devices, extra displays,
clean-machine installation and representative-user observations retain their
acceptance records. The dated gate identifies observed timings, source hashes,
result preservation, numerical controls and desktop walkthroughs.
