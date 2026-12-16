# Calculation workflow review demo

Open the workspace's **I-Simpa Workbench 02.html** and refresh an existing tab to
load the latest build. The browser demo remains trackpad-oriented: two-finger
movement pans, pinch zooms and right-drag orbits. The calculations below generate
synthetic/design-fixture data for interface review.

## Queue, failures and retries

1. Choose **File → Examples & lifecycle demo… → Open calculation recovery
   example**. It opens a separate prepared project in Calculate, preserving your
   previous work in Recent projects. Direct sound level, Total sound level and
   Energy echogram are included with appropriate example receivers.
2. Open **Calculations** from the workspace bar if needed. Use **Run current
   request**. Watch the selected record progress through its stages. A successful
   record offers **Inspect results**; it is linked to the captured result.
3. While a record is active, use **Queue current request** to add another snapshot.
   Check that only one queued record executes at a time. **Cancel** stops the
   selected attempt and keeps its log; it must not add a result.
4. Expand **Recovery examples**. Try **Preparation failure**, then select its
   record. Read the failure, suggested next action and expanded Log. **Locate in
   current model** is available when its example diagnostic has a matching current
   surface. The failure is scripted; the room was not damaged.
5. Use **Export log**. It identifies the demo executor, calculation, captured
   context, stages and error. Use **Restart captured inputs** to create a new
   attempt from the original snapshot. The failed record must remain available.
6. Try **Missing output**. It reaches output reading and then fails. It must not
   expose an invented result. Try **Interrupted run** and inspect its retained
   partial progress and restart instruction. No checkpoint resume is offered.
7. To compare restart choices, finish/cancel active work, change a material or
   request in the editable scenario, and return to the earlier record. Expand
   **Current inputs differ**. **Restart captured inputs** repeats the old request;
   **Run current inputs** captures the current scenario. Invalid current inputs
   must not silently replace valid captured inputs.
8. For session recovery, refresh while a record is active. After reopening, its
   state should be **Interrupted**, with retained inputs/logs and an explicit
   restart action. If the browser asks whether to leave, confirm only for this
   example. It must never resume silently or claim completion.
9. Archive a terminal record, enable **Show archived**, and restore it. Try
   **Remove record** and read the confirmation before choosing Keep or Remove.
   Removing a record retains any already captured result in Results.

## Energy-response comparison

1. In the recovery example, capture two successful runs containing **Energy
   echogram** at matching point receivers. You may use File → Scenarios to make
   an alternative and change an input between captures. Finish/cancel active or
   queued work before changing projects.
2. In **Results**, choose **Compare responses**, or select an energy echogram and use
   **Compare values**. Choose distinct Reference and Alternative runs, the same
   point receiver and a common frequency.
3. Inspect the two labelled traces and captured definitions. If their windows
   differ, the horizontal axis includes the longer window. Both are independently
   normalized to their own peak; this view compares relative shape/timing.
4. Use **Export responses** to save both complete time series. Try a moved or
   absent receiver, incompatible approach or missing band and confirm that the
   view explains the incompatibility and disables export.

## Report and portable study

1. From Results, choose **Report**. Select captured runs, edit the title/notes,
   choose a quantity/frequency and set a fixed legend. For an echogram, select a
   point receiver. Enable **Include sample-value tables** if needed.
2. Review the printable preview. Check that the run/scenario IDs and method/input
   context belong to the captured runs, including when the current model has
   changed. Unsupported or missing data must say Unavailable.
3. Use **Save definition**, then **Export HTML**. Open the downloaded HTML without
   the server; its figures and source context should remain available. **Print /
   PDF** opens the browser's print path where supported.
4. Use **File → Save project file**, then reopen the `.isimpa-study` copy. Confirm
   that runs, calculation records/logs, original assets and saved report definitions
   remain available. HTML is a report, not a replacement for this project package.

## Six advanced input/result examples

Open each through **File → Examples & lifecycle demo… → Advanced calculation
examples**. Each opens a separate small-room project in Calculate. Change inputs,
then use **Capture design preview** to inspect the captured fixture in Results.
Return to Calculate to change inputs and capture another preview; earlier previews
must retain their original inputs.

| Example | What to try and inspect |
| --- | --- |
| **Shared signal & phase** | Change Source B delay/relative gain, invert its polarity and rename the signal group. Inspect relative transfer magnitude, deep nulls and wrapped phase. These are not calibrated SPL or native room-response results. |
| **Decay fit & noise floor** | Start with the invalid fitting range and confirm that no numerical RT appears. Lower the example noise floor or choose a valid fit range, capture again and inspect the illustrative fit. Compare the captured definitions. |
| **STI missing inputs** | Leave Background noise blank, capture and inspect Missing/Unavailable. Fill the example 1 kHz noise level and capture again: the missing-input condition changes, but no STI score appears because the derivation is unavailable. |
| **Finite reflector & paths** | Change physical patch width and diagnostic frequency. Inspect whether the candidate centre lies on the patch and the footprint illustration. Candidate support must not acquire an SPL value or qualified path contribution. |
| **Directional response** | Change receiver yaw, then choose Binaural with a missing and a named HRTF reference. Confirm that a name alone does not create decoded/calibrated binaural data. |
| **Wave resources** | Inspect the resource-limit message, raise the example memory limit and capture again. The next state remains backend unavailable; a resource check does not create a pressure field or establish convergence. The fixed 8 GB request is illustrative. |

## Baseline review

Record any unclear action, blocked essential workflow, missing unit/reference,
false numerical impression, or unexpected loss of inputs/results. Check the same
flows in an ordinary laptop window and with relevant panels detached. Keep optional
Help on demand and the same Model / Calculate / Results shell.

This is a reviewable A07 candidate, not an A07 pass. Remaining legacy-editor,
industrial/fitting-zone, source/DSP/array, native reader/calibration and platform
coverage must remain explicit in the readiness review. Physical-device and
representative-user observations are separate from automated browser checks.

See [Decision 0021](decisions/0021-broader-calculation-workflow.md) for meaning and
boundaries, and the prototype's `qa/verification.json` for executed evidence and
artifact hashes. No pass counts are implied by this guide.

Saved report definitions reopen with the latest saved definition selected. Edited
report inputs/notes participate in the shared draft guard. Closing, switching a
saved definition or creating a new report reviews unsaved changes with Save and
continue, Discard changes and Keep editing; unavailable definitions can still be
reviewed without inventing results.
