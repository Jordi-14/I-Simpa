import { NativeJobProgress } from "./native-job-progress";
import React, { useState } from "react";
import { Button } from "./components";
import type { NativeClient, ProjectSnapshot, Job } from "./native-client";
import type {
  EarlySettings,
  CalculationScope,
} from "./native-contract.generated";
import { useDraftRegistration } from "./drafts";
export function NativeDirectCalculate({
  client,
  project,
  onProject,
  onJob,
  onProcessing,
  scope,
  job,
  onActivity,
  early = false,
}: {
  early?: boolean;
  job?: Job;
  onActivity: () => void;
  scope: CalculationScope;
  client: NativeClient;
  project: ProjectSnapshot;
  onProject: (p: ProjectSnapshot) => Promise<void>;
  onJob: (j: Job) => void;
  onProcessing: () => void;
}) {
  const initial = project.directSettings || {
      frequenciesHz: [63, 125, 250, 500, 1000, 2000, 4000, 8000],
      airAbsorption: true,
      occlusion: true,
    },
    [text, setText] = useState(initial.frequenciesHz.join(", ")),
    [air, setAir] = useState(initial.airAbsorption),
    [occlusion, setOcclusion] = useState(initial.occlusion),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [sweep, setSweep] = useState([100, 2000, 5]);
  const initialBoundary = project.earlySettings || {
    boundaryModel: "absorption-zero-phase",
    assumptionConfirmed: false,
    maxPathMs: 250,
    responses: [],
  };
  const [boundary, setBoundary] = useState<EarlySettings>(initialBoundary),
    [materialId, setMaterialId] = useState(
      project.entities.find((e) => e.ref.kind === "material")?.ref.entityId ||
        "",
    ),
    [side, setSide] = useState<"front" | "rear" | "both">("both");
  const frequencies = () =>
    text
      .split(/[\s,;]+/)
      .filter(Boolean)
      .map(Number);
  const dirty =
    JSON.stringify(frequencies()) !== JSON.stringify(initial.frequenciesHz) ||
    air !== initial.airAbsorption ||
    occlusion !== initial.occlusion ||
    (early && JSON.stringify(boundary) !== JSON.stringify(initialBoundary));
  const discard = () => {
    setText(initial.frequenciesHz.join(", "));
    setAir(initial.airAbsorption);
    setOcclusion(initial.occlusion);
    setBoundary(initialBoundary);
  };
  useDraftRegistration("native-direct-calculation", dirty, {
    owner: "native-direct-calculation",
    label: early ? "First-order calculation" : "Direct calculation",
    discard,
    edit: () =>
      document
        .querySelector<HTMLInputElement>('[aria-label="Direct frequencies"]')
        ?.focus(),
  });
  async function save(run = false) {
    setBusy(true);
    setError("");
    try {
      const scoped = await client.command<ProjectSnapshot>(
        "workspace.apply",
        { action: "calculation-scope", text: JSON.stringify(scope) },
        project.context,
      );
      let p = await client.command<ProjectSnapshot>(
        "workspace.apply",
        {
          action: "direct-settings",
          text: JSON.stringify({
            frequenciesHz: frequencies(),
            airAbsorption: air,
            occlusion: early ? true : occlusion,
          }),
        },
        scoped.context,
      );
      if (early)
        p = await client.command<ProjectSnapshot>(
          "workspace.apply",
          { action: "early-settings", text: JSON.stringify(boundary) },
          p.context,
        );
      await onProject(p);
      if (run)
        onJob(
          await client.command<Job>(
            "workspace.run",
            { method: early ? "coherent_early" : "coherent_direct" },
            p.context,
          ),
        );
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  const active = project.entities.filter(
      (e) =>
        e.ref.kind === "source" && scope.sourceIds.includes(e.ref.entityId),
    ),
    unconfigured = active.filter((e) => !e.sourceProcessing);
  const calibrations = active.flatMap((e) =>
      e.sourceProcessing?.model === "complex_point"
        ? [e.sourceProcessing.response || []]
        : [],
    ),
    commonFrequencies =
      calibrations[0]
        ?.map((row) => row[0])
        .filter((f) =>
          calibrations.every((rows) => rows.some((r) => r[0] === f)),
        ) || [];
  return (
    <main
      className="native-direct-setup"
      aria-label={
        early ? "First-order reflection setup" : "Coherent direct setup"
      }
    >
      {job && (
        <div className="native-calculation-live">
          <NativeJobProgress job={job} />
          <Button onClick={onActivity}>Calculations</Button>
        </div>
      )}
      {error && <p role="alert">{error}</p>}
      <section>
        <div className="section-heading">
          <h2>{early ? "Direct + first reflections" : "Direct sound"}</h2>
          <Button onClick={onProcessing}>Source processing</Button>
        </div>
        <p>
          {active.length} selected sources · {scope.receiverIds.length} selected
          receivers ·{" "}
          {early
            ? "direct / reflected / combined fields and point paths"
            : "direct SPL, signal phase and point transfer functions"}
        </p>
        {unconfigured.length > 0 && (
          <p className="request-problem">
            Configure calibrated processing for{" "}
            {unconfigured.map((e) => e.label).join(", ")}.
          </p>
        )}
        <p className="micro">
          Use Sources & receivers to choose the objects for this calculation.{" "}
          {early
            ? "One specular bounce per physical patch, with two-leg obstruction checks. Higher orders, diffraction and a statistical room tail are excluded."
            : "This method uses the declared point model and opaque visibility; reflected/diffracted energy and statistical fitting-zone losses are outside its scope."}
        </p>
      </section>
      <section>
        <h2>Frequency samples</h2>
        <label className="field">
          Discrete tones · Hz
          <input
            aria-label="Direct frequencies"
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
        </label>
        <div className="native-actions">
          {calibrations.length > 0 && (
            <Button
              disabled={!commonFrequencies.length}
              onClick={() => setText(commonFrequencies.join(", "))}
            >
              Use common calibration frequencies
            </Button>
          )}
          {["From", "To", "Step"].map((label, i) => (
            <label className="field" key={label}>
              {label} · Hz
              <input
                aria-label={"Sweep " + label}
                type="number"
                value={sweep[i]}
                onChange={(e) =>
                  setSweep((v) =>
                    v.map((x, k) => (k === i ? e.target.valueAsNumber : x)),
                  )
                }
              />
            </label>
          ))}
          <Button
            onClick={() => {
              if (
                !sweep.every(Number.isFinite) ||
                sweep[0] < 20 ||
                sweep[1] > 20000 ||
                sweep[2] <= 0 ||
                sweep[1] < sweep[0] ||
                (sweep[1] - sweep[0]) / sweep[2] > 999
              ) {
                setError("Use a positive step and at most 1,000 samples");
                return;
              }
              setText(
                Array.from(
                  { length: Math.floor((sweep[1] - sweep[0]) / sweep[2]) + 1 },
                  (_, i) => Number((sweep[0] + i * sweep[2]).toFixed(6)),
                ).join(", "),
              );
            }}
          >
            Use sweep
          </Button>
        </div>
        <p className="micro">
          These are individual frequencies, not octave-band averages. Complex
          phase is retained; broadband summation is unavailable.
        </p>
      </section>
      {early && (
        <section>
          <h2>Reflecting boundaries</h2>
          <label className="field">
            Pressure reflection model
            <select
              aria-label="Reflection boundary model"
              value={boundary.boundaryModel}
              onChange={(e) =>
                setBoundary((v) => ({
                  ...v,
                  boundaryModel: e.target
                    .value as EarlySettings["boundaryModel"],
                  assumptionConfirmed: false,
                }))
              }
            >
              <option value="absorption-zero-phase">
                Material absorption · zero phase assumption
              </option>
              <option value="rigid">Rigid · pressure coefficient +1</option>
            </select>
          </label>
          <label className="check">
            <input
              aria-label="Confirm reflection assumption"
              type="checkbox"
              checked={boundary.assumptionConfirmed}
              onChange={(e) =>
                setBoundary((v) => ({
                  ...v,
                  assumptionConfirmed: e.target.checked,
                }))
              }
            />
            {boundary.boundaryModel === "rigid"
              ? "Treat boundaries as ideal rigid reflectors except imported complex overrides."
              : "Use √(1 − α) as opaque specular reflection magnitude with zero phase assumed. This is not measured complex material data; scattering and transmission are excluded."}
          </label>
          <label className="field">
            Maximum reflected path · ms
            <input
              aria-label="Maximum reflection path"
              type="number"
              value={boundary.maxPathMs}
              onChange={(e) =>
                setBoundary((v) => ({
                  ...v,
                  maxPathMs: e.target.valueAsNumber,
                }))
              }
            />
          </label>
          <details>
            <summary>
              Complex material response overrides · {boundary.responses.length}
            </summary>
            <label className="field">
              Material
              <select
                aria-label="Reflection material"
                value={materialId}
                onChange={(e) => setMaterialId(e.target.value)}
              >
                {project.entities
                  .filter((e) => e.ref.kind === "material")
                  .map((e) => (
                    <option key={e.ref.entityId} value={e.ref.entityId}>
                      {e.label}
                    </option>
                  ))}
              </select>
            </label>
            <label className="field">
              Side
              <select
                aria-label="Reflection material side"
                value={side}
                onChange={(e) => setSide(e.target.value as typeof side)}
              >
                <option value="both">Both sides</option>
                <option value="front">Normal side</option>
                <option value="rear">Opposite side</option>
              </select>
            </label>
            <label className="field">
              CSV · frequency_hz,real,imaginary
              <input
                aria-label="Complex boundary CSV"
                type="file"
                accept=".csv"
                onChange={async (e) => {
                  try {
                    const file = e.target.files?.[0];
                    if (!file) return;
                    if (file.size > 200000)
                      throw Error("Use a CSV below 200 KB");
                    const csv = await file.text(),
                      lines = csv.trim().split(/\r?\n/);
                    if (lines.shift() !== "frequency_hz,real,imaginary")
                      throw Error("Use frequency_hz,real,imaginary");
                    const rows = lines.map((r) => r.split(",").map(Number));
                    setBoundary((v) => ({
                      ...v,
                      responses: [
                        ...v.responses.filter(
                          (r) => r.materialId !== materialId || r.side !== side,
                        ),
                        { materialId, side, name: file.name, csv, rows },
                      ],
                    }));
                  } catch (e) {
                    setError(String(e));
                  }
                }}
              />
            </label>
            {boundary.responses.map((r) => (
              <p key={r.materialId + r.side}>
                {
                  project.entities.find((e) => e.ref.entityId === r.materialId)
                    ?.label
                }{" "}
                · {r.side} · {r.name} · {r.rows.length} exact samples{" "}
                <button
                  onClick={() =>
                    setBoundary((v) => ({
                      ...v,
                      responses: v.responses.filter((x) => x !== r),
                    }))
                  }
                >
                  Remove override
                </button>
              </p>
            ))}
            <p className="micro">
              Dimensionless complex pressure coefficients, |R| ≤1. Selected
              frequencies must exist exactly. Original CSV and phase convention
              are retained.
            </p>
          </details>
        </section>
      )}
      <section>
        <h2>Propagation</h2>
        <label className="check">
          <input
            type="checkbox"
            checked={air}
            onChange={(e) => setAir(e.target.checked)}
          />
          Atmospheric absorption at project conditions
        </label>
        <label className="check">
          <input
            type="checkbox"
            disabled={early}
            checked={early || occlusion}
            onChange={(e) => setOcclusion(e.target.checked)}
          />
          Opaque geometry obstruction
        </label>
        <p className="micro">
          Mapping values are point samples within each retained polygon cell.
          Each sampled point matches an individual receiver at that coordinate.
        </p>
      </section>
      <div className="native-actions">
        <Button disabled={busy || !dirty} onClick={discard}>
          Discard changes
        </Button>
        <Button disabled={busy} onClick={() => void save()}>
          Apply {early ? "reflection" : "direct"} settings
        </Button>
        <Button
          icon="play"
          data-direct-run
          className="primary"
          disabled={
            busy ||
            !!unconfigured.length ||
            !active.length ||
            (early && !boundary.assumptionConfirmed)
          }
          onClick={() => void save(true)}
        >
          Run {early ? "first reflections" : "coherent direct"}
        </Button>
      </div>
    </main>
  );
}
