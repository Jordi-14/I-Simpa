# EASE acoustic-calculation coverage register

Updated 2026-11-29. State: **planned**, not numerically qualified.
This is separate from the native I-Simpa [legacy inventory](legacy-parity.md).
S15 owns exact product/build/module profiles, definitions, oracles and tolerances.
A row being listed or a browser panel existing does not qualify its calculation.

Comparison profile: EASE 4.4.78 is a candidate; the exact legacy build and EASE 5
edition/build/modules are **not pinned yet**. The Rev.72 April 2025 guide is a
historical crosswalk, not a moving latest-version target. Numerical references,
rights/platform evidence and per-row tolerances are not established by this file.

States may become implemented-unqualified, qualified-for-profile, blocked or
not-applicable-with-reason only with linked evidence. Applicable acoustic rows
EP-01–29/31 close QP; EP-30/QS exchange and EP-32's separate scope remain distinct.
S16-A can qualify its simple rows earlier without claiming full S16 or QP.

| ID | Family | Owner / required proof | State | Definition / oracle / tolerance evidence |
|---|---|---|---|---|
| EP-01 | Room/air parameters and source/input spectrum | S03/S16: SI units, area/volume, material coverage, atmospheric model, noise, input/global EQ and calibrated source basis; independent unit/reference checks. | planned | S15 profile/reference definition pending |
| EP-02 | Absorption area, Sabine/Eyring RT and fast room estimates | TCR/S16: audit native formulas/options, air-loss convention, measured-versus-estimated RT and singular/invalid geometries; numerical references. | planned | S15 profile/reference definition pending |
| EP-03 | Direct SPL at points and audience/physical surfaces | S05/S06: calibrated pressure samples, source orientation, visibility mode and receiver estimator; no dependence on a closed-room mesh for free-field studies. | planned | S15 profile/reference definition pending |
| EP-04 | Power/complex summation, weighting and bandwidth | S03/S05/S16: recorded source coherence, tonal versus band-integrated results and supported A/C/Z filters; legacy pressure/velocity-energy estimators remain distinct typed definitions. | planned | S15 profile/reference definition pending |
| EP-05 | Arrival times and direct shadow handling | S05/S16: defined acoustic/electrical time reference, valid/missing arrivals and qualified obstruction; a blocked ray is not a diffraction solution. | planned | S15 profile/reference definition pending |
| EP-06 | Loudspeaker overlap and density | S16: frozen level thresholds, source qualification, ties and counts; distinguish angular/coverage overlap from a sound-pressure sum. | planned | S15 profile/reference definition pending |
| EP-07 | ITD gap and localized-source direction | S16: explicit first/next qualifying arrivals, relative-level/precedence rule, direction frame and unavailable states. | planned | S15 profile/reference definition pending |
| EP-08 | D/R ratio and critical distance | S16/S17: define direct/reverberant components and the statistical or response-derived estimator; do not equate an estimate with a resolved modal field. | planned | S15 profile/reference definition pending |
| EP-09 | Standard statistical Total SPL | S16: defined direct and diffuse/statistical contributions, source normalization and valid-room assumptions; exact legacy profile only when separately tested. | planned | S15 profile/reference definition pending |
| EP-10 | Selected early reflections plus a statistical residual | S08/S10/S16: complex early paths where supported, exclusive residual allocation, order/time limits and profile-specific normalization; preserve separately inspectable components. | planned | S15 profile/reference definition pending |
| EP-11 | Reflection paths and reflectograms | S08/S18: stable path IDs, surfaces, arrival direction, length/delay, losses and frequency response; distinguish discovered candidates from evaluated arrivals. | planned | S15 profile/reference definition pending |
| EP-12 | Full-length geometric response with scattering | SPPS/S17: supported specular/scattered/transmitted energy, complete response duration, stochastic convergence, source radiation and receiver normalization; equivalent output family rather than claimed identical AURA internals. | planned | S15 profile/reference definition pending |
| EP-13 | Local decay at receiver locations | S17: a separately qualified receiver-origin/local-decay calculation, domain/loss rules and convergence; do not relabel one source's RT estimate as source-independent local decay. | planned | S15 profile/reference definition pending |
| EP-14 | EDT, T10/T20/T30 and user decay fits | Shared metrics/S17: onset, backward integration, decay window, noise/truncation handling, fit diagnostics and invalid results. | planned | S15 profile/reference definition pending |
| EP-15 | Early/late sound levels and split-time levels | S16/S17: named L7/L50/L80/custom windows where applicable, absolute calibration and consistent discrete-arrival/energy-bin integration. | planned | S15 profile/reference definition pending |
| EP-16 | Clarity and definition | S16/S17: C7/C50/C80/custom splits and D50/other explicitly defined windows; statistical and response-derived approaches have different identities. | planned | S15 profile/reference definition pending |
| EP-17 | Centre time and sound strength G | S17: correct time weighting and calibrated reference energy; normalized responses do not automatically supply absolute G. | planned | S15 profile/reference definition pending |
| EP-18 | Lateral metrics and directional room measures | S17/S18: LF/LFC and applicable lateral quantities require suitable directional channels; stage-support outputs are separately tagged research extensions when outside the pinned EASE inventory. | planned | S15 profile/reference definition pending |
| EP-19 | STI, MTF and speech/noise corrections | S09: the selected standard edition/corrigendum, qualified temporal inputs, level/noise/masking and intermediate values; reuse one service from all result views. | planned | S15 profile/reference definition pending |
| EP-20 | STI operating-level optimization | S09/S17/B5-04: recombine unchanged propagation over permitted operating levels, define receiver/area objective and constraints, and version the optimization; no propagation rerun solely for eligible noise/level changes. | planned | S15 profile/reference definition pending |
| EP-21 | Historical RaSTI, ALcons, AI/privacy quantities | S17: each named definition/profile has its own references and tests; empirical conversions are not renamed current STI. | planned | S15 profile/reference definition pending |
| EP-22 | Speech/music echo criteria | S17/S18: identified criterion, frequency weighting, integration and directional prerequisites; show diagnostic curves and criterion limits. | planned | S15 profile/reference definition pending |
| EP-23 | Probe-class response analysis | S18: pressure IR, reflectogram/energy echogram, ETC, frequency/phase, decay and waterfall views with meaningful axes, filtering and predicted/synthesized identity. | planned | S15 profile/reference definition pending |
| EP-24 | Binaural response and IACC | S18: qualified left/right responses, orientation/HRTF identity, correlation windows and independent signal tests; unavailable from scalar SPL alone. | planned | S15 profile/reference definition pending |
| EP-25 | Mono, binaural and B-format/ambisonic auralization | S18: directional rendering where supported, channel normalization/order, resampling, multichannel convolution and gain preservation; listening normalization is a separate playback setting. | planned | S15 profile/reference definition pending |
| EP-26 | Source/directivity/frequency response inspection | S03/S11/S18: calibrated complex response, supported angular/frequency interpolation and near/far-field range; acoustic power requires the corresponding source definition/integration. | planned | S15 profile/reference definition pending |
| EP-27 | Arrays, clusters, steering and line-source configurations | S07/S11: element/configuration identity, complex routing/filters and qualified radiation model; manufacturer-specific support only for authorized datasets/providers. | planned | S15 profile/reference definition pending |
| EP-28 | Operating level, headroom and maximum SPL | S03/S11: expose only quantities supported by source data and declared RMS/peak/nonlinear limits; a linear normalized radiator does not supply limiter behavior. | planned | S15 profile/reference definition pending |
| EP-29 | Maps, distributions, comparisons and reports | B4/B5 plus scientific owners: clipped sampling-domain areas, raw exports, threshold statistics and explicitly defined dB/power averaging; no silent resampling or estimator substitution to match a legend. | planned | S15 profile/reference definition pending |
| EP-30 | Project, material, configuration and loudspeaker-file exchange | S19/relevant adapters: independent version/rights/support matrix. Missing FRD/GLL/SGLC or database access does not erase physical capability, and physical capability does not qualify the reader. | planned | S15 profile/reference definition pending |
| EP-31 | Calculation controls and captured provenance | B3/scientific adapters: effective source sets, order/time/particle/scattering settings, bands, seeds/threads and convergence; unsupported vendor controls are mapped explicitly or reported, never silently ignored. | planned | S15 profile/reference definition pending |
| EP-32 | Remaining legacy/non-acoustic features | S15 inventories light/infrared, texture/visualization and database/editor gaps separately for a scope decision. QP is acoustic-calculation coverage; it is not literal parity with every historical EASE feature or separate AFMG product. | planned | S15 profile/reference definition pending |
