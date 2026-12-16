# Coherent direct point field — acceptance profile

Frozen acceptance profile for the bounded 15 December 2026 implementation.

Analytical controls use an independent scalar complex expression, not the
production vectorized helper. Relative pressure/power tolerance is 1e-10 away
from nulls, absolute pressure tolerance 1e-10 Pa at nulls, level tolerance
1e-8 dB, and phase tolerance 1e-7 degrees away from invalid samples. Rounded
published ISO atmospheric controls allow 0.03 dB/km rounding error at 20 °C,
50% RH, 101325 Pa (1, 4 and 8 kHz). No table comparison qualifies all conditions.

Required controls:

1. Declared RMS reference SPL at reference distance; doubling distance loses
   6.020599913 dB without atmospheric loss. Check travel phase independently.
2. Equal coherent pair +6.020599913 dB; independent pair +3.010299957 dB.
3. Reversed equal pair cancels in pressure. Phase is invalid at nulls.
4. A 2 ms relative delay produces notches at 250 and 750 Hz, a peak at 500 Hz.
5. Separated sources match the independent scalar pressure oracle across positions.
6. Complex reference travel is removed once; absent samples/phase are rejected.
7. Opaque intersection is two-sided, finite and excludes source/receiver endpoints.
8. A polygon sample and point receiver at the same coordinate agree; drawing
   tessellation never alters the measured row. Retain holes and boundary cells.
9. Source channel gain/delay reach fresh SPPS input export once. SPPS retains its
   energy-only model. Source assets and legacy defaults remain unchanged.
10. Scenario isolation, undo, discrete settings, retained complex CSV, successful
    jobs, cancellation, failed/malformed outputs, captured retries, recovery,
    comparison rules, saved inspections and `.isimpa` save/reopen work end to end.
11. Actual UI exercises source processing, source/receiver selection, one/two
    sources, phase, transfer notch plots, overlays, manual map scale retention,
    2D/3D inspection, exports, saved inspection and reopen. Capture screenshots.
12. Run a small ideal pair demonstration and a separately named ideal-model
    Laboratori scenario. Preserve the original study hash and historical runs.

Report elapsed time and sample counts for real executions. Run workloads
serially. Stop each test-owned server/browser after evidence is captured.

Limitations: this is an omnidirectional calibrated point-source direct field.
No manufacturer phase inference, spatial directional complex interpolation,
arbitrary filter design, reflection/hybrid, room-mode, edge, cabinet near-field,
commercial-array or all-platform scientific qualification is claimed.
