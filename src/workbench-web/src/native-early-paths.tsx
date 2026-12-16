import React, { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import type { NativeClient, Dataset, ProjectSnapshot } from "./native-client";
import type {
  EarlyPath,
  EarlyPathBundle,
  EarlyView,
} from "./native-contract.generated";
import { NativeScene } from "./native-scene";
import type { SceneEngine } from "./scene";
import "./native-early-paths.css";
type Paths = Extract<Dataset, { kind: "saved_paths" }>;
const haasTimes = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100],
  haasLevels = [12.5, 9.5, 5, 0, -4, -8, -11, -13.5, -15.5, -17, -18];
const escape = (v: unknown) =>
  String(v).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ]!,
  );
const download = (name: string, text: string, type: string) => {
  const u = URL.createObjectURL(new Blob([text], { type })),
    a = document.createElement("a");
  a.href = u;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(u), 2000);
};
function value(p: EarlyPath, k: number) {
  const a = Math.hypot(p.realPa[k], p.imaginaryPa[k]);
  return a > 1e-10 ? 20 * Math.log10(a / 20e-6) : null;
}
export function NativeEarlyPaths({
  client,
  project,
  dataset,
  frequency,
  onProject,
  onError,
  raw,
}: {
  client: NativeClient;
  project: ProjectSnapshot;
  dataset: Paths;
  frequency: number;
  onProject: (p: ProjectSnapshot) => void;
  onError: (e: string) => void;
  raw: boolean;
}) {
  const saved =
    project.earlyView?.datasetId === dataset.datasetId
      ? project.earlyView
      : null;
  const [bundle, setBundle] = useState<EarlyPathBundle | null>(null),
    [sourceId, setSource] = useState(saved?.sourceId || ""),
    [hidden, setHidden] = useState(saved?.hiddenSurfaceIds || []),
    [groups, setGroups] = useState(saved?.hiddenGroups || []),
    [selected, setSelected] = useState(saved?.selectedPathId || ""),
    [haas, setHaas] = useState(saved?.haas || false),
    [relative, setRelative] = useState(saved?.relative ?? true),
    [from, setFrom] = useState(saved?.fromMs ?? 0),
    [to, setTo] = useState(saved?.toMs ?? 100),
    [min, setMin] = useState(saved?.minDb ?? -60),
    [max, setMax] = useState(saved?.maxDb ?? 15),
    [search, setSearch] = useState(""),
    [name, setName] = useState(
      saved?.name || "First-order reflection inspection",
    ),
    [saving, setSaving] = useState(false),
    [engine, setEngine] = useState<SceneEngine | null>(null),
    [allPaths, setAllPaths] = useState(false);
  const chartDrag = useRef<{
    x: number;
    y: number;
    from: number;
    to: number;
    min: number;
    max: number;
  } | null>(null);
  const root = useRef<HTMLDivElement>(null),
    pathGroup = useRef<THREE.Group | null>(null),
    pathHit = useRef(false),
    drag = useRef<{ x: number; y: number; drag: boolean } | null>(null);
  useEffect(() => {
    let stopped = false;
    setBundle(null);
    void (async () => {
      const r = await client.request(
          "/api/v1/assets/" + dataset.pathsAsset.assetId,
        ),
        bytes = await r.arrayBuffer(),
        hash = [...new Uint8Array(await crypto.subtle.digest("SHA-256", bytes))]
          .map((x) => x.toString(16).padStart(2, "0"))
          .join("");
      if (hash !== dataset.pathsAsset.sha256)
        throw Error("Captured path asset checksum mismatch");
      const data = JSON.parse(
        new TextDecoder().decode(bytes),
      ) as EarlyPathBundle;
      if (
        data.schema !== "isimpa.early-paths/1" ||
        data.paths.some(
          (p) =>
            p.realPa.length !== data.frequenciesHz.length ||
            p.imaginaryPa.length !== data.frequenciesHz.length,
        )
      )
        throw Error("Unsupported captured path axes");
      if (!stopped) {
        setBundle(data);
        if (!sourceId) setSource(data.sources[0]?.id || "");
      }
    })().catch((e) => {
      if (!stopped) onError(String(e));
    });
    return () => {
      stopped = true;
    };
  }, [dataset.datasetId]);
  useEffect(() => {
    const node = root.current?.querySelector<SVGSVGElement>(
      "svg[data-early-chart]",
    );
    if (!node) return;
    const wheel = (e: WheelEvent) => {
      e.preventDefault();
      const span = to - from,
        rect = node.getBoundingClientRect();
      if (e.ctrlKey) {
        const factor = Math.exp(e.deltaY * 0.008),
          at = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width)),
          newSpan = Math.max(0.1, Math.min(5000, span * factor));
        setFrom(from + at * (span - newSpan));
        setTo(from + at * (span - newSpan) + newSpan);
      } else {
        const shift = (e.deltaX / rect.width) * span;
        setFrom(from + shift);
        setTo(to + shift);
        const db = (e.deltaY / rect.height) * (max - min);
        setMin(min + db);
        setMax(max + db);
      }
    };
    node.addEventListener("wheel", wheel, { passive: false });
    return () => node.removeEventListener("wheel", wheel);
  }, [bundle, from, to, min, max]);
  const paths = useMemo(
    () =>
      bundle?.paths.filter(
        (p) =>
          p.receiverId === dataset.receiverId &&
          (!sourceId || p.sourceId === sourceId),
      ) || [],
    [bundle, dataset.receiverId, sourceId],
  );
  const visible = paths.filter(
    (p) =>
      p.order === 0 ||
      (!p.surfaceIds.some((id) => hidden.includes(id)) &&
        !p.groups.some((g) => groups.includes(g))),
  );
  const reference = visible
      .filter((p) => p.order === 0)
      .sort((a, b) => a.arrivalS - b.arrivalS)[0],
    k = Math.max(0, bundle?.frequenciesHz.indexOf(frequency) ?? 0),
    referenceDb = reference ? value(reference, k) : null;
  const current = visible.find((p) => p.id === selected) || null;
  const currentSource = bundle?.sources.find((s) => s.id === current?.sourceId);
  const currentPatch = bundle?.patches.find((p) => p.id === current?.patchId);
  const boundaryIndex =
    current &&
    currentPatch &&
    current.pointsM[0].reduce((a, v, i) => a + v * currentPatch.normal[i], 0) <
      currentPatch.distance
      ? 1
      : 0;
  const currentBoundary =
    current?.boundary[boundaryIndex] || current?.boundary[0];
  const x = (p: EarlyPath) =>
      p.arrivalS * 1000 -
      (relative && reference ? reference.arrivalS * 1000 : 0),
    level = (p: EarlyPath) => {
      const n = value(p, k);
      return n === null
        ? null
        : relative && referenceDb !== null
          ? n - referenceDb
          : n;
    };
  const faces = [
      ...new Map((bundle?.surfaces || []).map((f) => [f.id, f])).values(),
    ],
    groupNames = [...new Set(faces.map((f) => f.group))].sort();
  useEffect(() => {
    if (bundle && selected && !visible.some((p) => p.id === selected))
      setSelected("");
  }, [sourceId, hidden.join(","), groups.join(","), dataset.datasetId]);
  const entities = useMemo(() => {
    if (!bundle) return [];
    const refs = (
      id: string,
      kind: "source" | "surface" | "point_receiver",
    ) => ({
      projectId: project.context.projectId,
      scenarioId: project.context.scenarioId,
      entityId: id,
      kind,
    });
    const props = (position: number[]) =>
      "xyz".split("").map((a, i) => ({
        spec: {
          key: "position." + a,
          label: a,
          valueType: "number" as const,
          unit: "m",
          minimum: null,
          maximum: null,
          readOnly: true,
          required: true,
          choices: [],
        },
        value: position[i],
        state: "known" as const,
        provenance: dataset.provenance,
      }));
    return [
      ...faces.map((f) => ({
        ref: refs(f.id, "surface"),
        label: f.name,
        parentId: null,
        nativeScope: "object" as const,
        properties: [],
      })),
      ...bundle.sources.map((s) => ({
        ref: refs(s.id, "source"),
        label: s.name,
        parentId: null,
        nativeScope: "object" as const,
        properties: props(s.positionM),
      })),
      {
        ref: refs(dataset.receiverId, "point_receiver"),
        label: dataset.receiverLabel || "Receiver",
        parentId: null,
        nativeScope: "object" as const,
        properties: props(dataset.positionM!),
      },
    ];
  }, [bundle, dataset.datasetId]);
  const selectedIds = current?.surfaceIds || [];
  const sceneProject = {
    ...project,
    geometry: dataset.contextGeometry || null,
    geometryUnavailableReason: null,
    entities,
    selection: entities
      .filter((e) => selectedIds.includes(e.ref.entityId))
      .map((e) => e.ref),
  };
  useEffect(() => {
    if (!engine) return;
    const group = new THREE.Group(),
      shown = allPaths
        ? visible.slice(0, 1000)
        : current
          ? [current]
          : visible.filter((p) => p.order === 0);
    for (const path of shown) {
      const picked = path.id === selected,
        color = picked ? "#d27829" : path.order === 0 ? "#377ea6" : "#638e84",
        material = new THREE.LineBasicMaterial({
          color,
          transparent: true,
          opacity: picked ? 1 : 0.35,
          depthTest: false,
        }),
        line = new THREE.Line(
          new THREE.BufferGeometry().setFromPoints(
            path.pointsM.map((p) => new THREE.Vector3(...p)),
          ),
          material,
        );
      line.userData.pathId = path.id;
      line.renderOrder = 2100;
      group.add(line);
      if (picked && path.order === 1) {
        const sphere = new THREE.Mesh(
          new THREE.SphereGeometry(0.09, 14, 10),
          new THREE.MeshBasicMaterial({ color: "#d27829", depthTest: false }),
        );
        sphere.position.set(
          path.pointsM[1][0],
          path.pointsM[1][1],
          path.pointsM[1][2],
        );
        sphere.userData.pathId = path.id;
        sphere.renderOrder = 2101;
        group.add(sphere);
      }
    }
    engine.scene.add(group);
    pathGroup.current = group;
    return () => {
      engine.scene.remove(group);
      group.traverse((o) => {
        const m = o as THREE.Mesh;
        m.geometry?.dispose();
        if (m.material)
          (Array.isArray(m.material) ? m.material : [m.material]).forEach((x) =>
            x.dispose(),
          );
      });
      pathGroup.current = null;
    };
  }, [engine, selected, allPaths, visible.map((p) => p.id).join(",")]);
  const toggle = (id: string, list: string[], setter: (v: string[]) => void) =>
    setter(list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);
  function metadata() {
    return {
      datasetId: dataset.datasetId,
      runId: dataset.runId,
      inputHash: dataset.inputHash,
      geometryHash: dataset.geometryHash,
      sources: bundle?.sources,
      patches: bundle?.patches,
      soundSpeedMs: bundle?.soundSpeedMs,
      frequencyHz: frequency,
      sourceId,
      hiddenSurfaceIds: hidden,
      hiddenGroups: groups,
      selectedPathId: selected,
      relative,
      haas,
      rangeMs: [from, to],
      rangeDb: [min, max],
      settings: bundle?.settings,
      diagnostics: bundle?.diagnostics,
      provenance: dataset.provenance,
    };
  }
  function csv() {
    const quote = (v: unknown) =>
      '"' + String(v ?? "").replaceAll('"', '""') + '"';
    download(
      "first-order-paths.csv",
      [
        "# " + JSON.stringify(metadata()),
        "path,source,input,receiver,order,propagation_s,arrival_s,length_m,frequency_hz,real_pa,imaginary_pa,rms_spl_db,phase_deg,surfaces,groups,points_m,incidence_cosine,boundary",
        ...visible.flatMap((p) =>
          bundle!.frequenciesHz.map((f, i) =>
            [
              p.id,
              p.sourceId,
              p.signalId,
              p.receiverId,
              p.order,
              p.propagationTimeS,
              p.arrivalS,
              p.lengthM,
              f,
              p.realPa[i],
              p.imaginaryPa[i],
              value(p, i),
              Math.hypot(p.realPa[i], p.imaginaryPa[i]) > 1e-10
                ? (Math.atan2(p.imaginaryPa[i], p.realPa[i]) * 180) / Math.PI
                : null,
              p.surfaceIds.join(";"),
              p.groups.join(";"),
              JSON.stringify(p.pointsM),
              p.incidenceCosine,
              JSON.stringify(p.boundary),
            ]
              .map(quote)
              .join(","),
          ),
        ),
      ].join("\n"),
      "text/csv",
    );
  }
  function svg() {
    const node = root.current?.querySelector("svg[data-early-chart]");
    if (!node) return "";
    const copy = node.cloneNode(true) as SVGSVGElement;
    copy.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    const m = document.createElementNS(
      "http://www.w3.org/2000/svg",
      "metadata",
    );
    m.textContent = JSON.stringify(metadata());
    copy.prepend(m);
    return new XMLSerializer().serializeToString(copy);
  }
  function report() {
    const route = engine
      ? '<h2>Selected physical route</h2><img alt="Captured reflection route" style="width:100%" src="' +
        engine.exportViewImage(1200, "png", 700) +
        '">'
      : "";
    download(
      "first-order-reflection-report.html",
      '<!doctype html><meta charset="utf-8"><title>' +
        escape(name) +
        '</title><style>body{font:15px system-ui;color:#263e50;margin:30px auto;max-width:1100px}svg{width:100%}pre{white-space:pre-wrap;overflow-wrap:anywhere}@media print{button{display:none}}</style><button onclick="print()">Print / Save PDF</button><h1>' +
        escape(name) +
        "</h1><p>Captured direct and first-order specular paths. Individual path levels, not a pressure waveform or a statistical room response. Filters hide paths; they do not simulate removing geometry.</p>" +
        svg() +
        route +
        "<details><summary>Frozen values and provenance</summary><pre>" +
        escape(
          JSON.stringify({ inspection: metadata(), paths: visible }, null, 2),
        ) +
        "</pre></details>",
      "text/html",
    );
  }
  useEffect(() => {
    const event = (e: Event) => {
      const kind = (e as CustomEvent).detail;
      if (kind === "csv") csv();
      else if (kind === "figure")
        download("first-order-echogram.svg", svg(), "image/svg+xml");
      else if (kind === "report") report();
    };
    window.addEventListener("isimpa-early-export", event);
    return () => window.removeEventListener("isimpa-early-export", event);
  });
  async function save() {
    setSaving(true);
    try {
      const definition: EarlyView = {
        datasetId: dataset.datasetId,
        frequencyHz: frequency,
        name,
        sourceId: sourceId || null,
        hiddenSurfaceIds: hidden,
        hiddenGroups: groups,
        selectedPathId: selected || null,
        haas,
        relative,
        fromMs: from,
        toMs: to,
        minDb: min,
        maxDb: max,
      };
      onProject(
        await client.command<ProjectSnapshot>(
          "workspace.apply",
          { action: "early-view", text: JSON.stringify(definition) },
          project.context,
        ),
      );
    } catch (e) {
      onError(String(e));
    } finally {
      setSaving(false);
    }
  }
  if (!bundle)
    return <p role="status">Loading checksum-verified reflection paths…</p>;
  const xx = (ms: number) => 60 + ((ms - from) / (to - from)) * 550,
    yy = (db: number) => 275 - ((db - min) / (max - min)) * 220;
  return (
    <div
      ref={root}
      className="native-early-paths"
      aria-label="Captured reflection viewer"
    >
      <div className="native-early-toolbar">
        <label>
          Source
          <select
            aria-label="Path source"
            value={sourceId}
            onChange={(e) => setSource(e.target.value)}
          >
            <option value="">All captured sources</option>
            {bundle.sources.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </label>
        <label className="check">
          <input
            type="checkbox"
            aria-label="Relative path axes"
            checked={relative}
            disabled={!reference}
            onChange={(e) => {
              setRelative(e.target.checked);
              if (e.target.checked) {
                setMin(-60);
                setMax(15);
              } else {
                setMin(10);
                setMax(90);
              }
            }}
          />
          Relative to earliest direct
        </label>
        <label className="check">
          <input
            type="checkbox"
            aria-label="Show native Haas diagram"
            checked={haas}
            disabled={!relative || !reference}
            onChange={(e) => setHaas(e.target.checked)}
          />
          Haas (approx.)
        </label>
        <details className="native-early-filter">
          <summary>
            Hide echoes coming from
            {hidden.length + groups.length
              ? " · " + (hidden.length + groups.length)
              : ""}
          </summary>
          <div>
            <input
              aria-label="Find path faces or groups"
              placeholder="Find a face or group…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <button
              onClick={() => {
                setHidden([]);
                setGroups([]);
              }}
            >
              Clear exclusions
            </button>
            <strong>Groups</strong>
            {groupNames
              .filter((g) => g.toLowerCase().includes(search.toLowerCase()))
              .map((g) => (
                <label key={g}>
                  <input
                    type="checkbox"
                    aria-label={"Hide path group " + g}
                    checked={groups.includes(g)}
                    onChange={() => toggle(g, groups, setGroups)}
                  />
                  {g || "Ungrouped"}
                </label>
              ))}
            <strong>Surfaces</strong>
            {faces
              .filter((f) =>
                (f.name + " " + f.group)
                  .toLowerCase()
                  .includes(search.toLowerCase()),
              )
              .slice(0, 1000)
              .map((f) => (
                <label key={f.id}>
                  <input
                    type="checkbox"
                    aria-label={"Hide path surface " + f.id}
                    checked={hidden.includes(f.id) || groups.includes(f.group)}
                    disabled={groups.includes(f.group)}
                    onChange={() => toggle(f.id, hidden, setHidden)}
                  />
                  {f.name}
                  <small>{f.group}</small>
                </label>
              ))}
          </div>
        </details>
        <span>
          {visible.length} / {paths.length} paths
        </span>
      </div>
      <div className="native-early-toolbar">
        {[
          ["From · ms", from, setFrom, to, true],
          ["To · ms", to, setTo, from, false],
          ["Minimum · dB", min, setMin, max, true],
          ["Maximum · dB", max, setMax, min, false],
        ].map(([label, v, setter, other, lower]) => (
          <label key={String(label)}>
            {String(label)}
            <input
              aria-label={String(label)}
              type="number"
              value={v as number}
              onChange={(e) => {
                const n = e.target.valueAsNumber;
                if (
                  Number.isFinite(n) &&
                  (lower ? n < (other as number) : n > (other as number))
                )
                  (setter as (v: number) => void)(n);
              }}
            />
          </label>
        ))}
        <button
          onClick={() => {
            setFrom(0);
            setTo(100);
          }}
        >
          First 100 ms
        </button>
        <button
          onClick={() => {
            setFrom(0);
            setTo(Math.max(10, ...visible.map((p) => x(p))) * 1.05);
          }}
        >
          Full paths
        </button>
      </div>
      <div className="native-early-layout">
        <div>
          <svg
            data-early-chart
            onPointerDown={(e) => {
              if (
                e.button !== 0 ||
                (e.target as Element).closest("[data-early-path]")
              )
                return;
              chartDrag.current = {
                x: e.clientX,
                y: e.clientY,
                from,
                to,
                min,
                max,
              };
              e.currentTarget.setPointerCapture(e.pointerId);
            }}
            onPointerMove={(e) => {
              const d = chartDrag.current;
              if (!d) return;
              const r = e.currentTarget.getBoundingClientRect(),
                dt = ((e.clientX - d.x) / r.width) * (d.to - d.from),
                db = ((e.clientY - d.y) / r.height) * (d.max - d.min);
              setFrom(d.from - dt);
              setTo(d.to - dt);
              setMin(d.min + db);
              setMax(d.max + db);
            }}
            onPointerUp={(e) => {
              chartDrag.current = null;
              if (e.currentTarget.hasPointerCapture(e.pointerId))
                e.currentTarget.releasePointerCapture(e.pointerId);
            }}
            onPointerCancel={() => {
              chartDrag.current = null;
            }}
            viewBox="0 0 640 330"
            aria-label="First-order path echogram"
            style={{
              background: "white",
              fontFamily: "system-ui",
              fontSize: 12,
            }}
          >
            <defs>
              <clipPath id="early-chart-clip">
                <rect x="60" y="55" width="550" height="220" />
              </clipPath>
            </defs>
            <text x="60" y="24" fill="#263e50">
              {frequency} Hz · individual path RMS levels ·{" "}
              {relative ? "dB re earliest direct" : "dB re 20 µPa"}
            </text>
            {[0, 0.25, 0.5, 0.75, 1].map((t) => {
              const v = min + t * (max - min);
              return (
                <g key={t}>
                  <path d={"M60 " + yy(v) + "H610"} stroke="#dce5eb" />
                  <text x="50" y={yy(v) + 4} textAnchor="end" fill="#587083">
                    {v.toFixed(0)}
                  </text>
                  <text
                    x={60 + t * 550}
                    y="299"
                    textAnchor="middle"
                    fill="#587083"
                  >
                    {(from + t * (to - from)).toFixed(1)}
                  </text>
                </g>
              );
            })}
            <g clipPath="url(#early-chart-clip)">
              {haas && relative && reference && (
                <path
                  d={haasTimes
                    .map(
                      (t, i) =>
                        (i ? "L" : "M") + xx(t) + "," + yy(haasLevels[i]),
                    )
                    .join(" ")}
                  fill="none"
                  stroke="#a77889"
                  strokeDasharray="5 4"
                />
              )}
              {visible.map((p) => {
                const v = level(p);
                if (v === null) return null;
                return (
                  <g
                    key={p.id}
                    data-early-path={p.id}
                    onClick={() => setSelected(p.id)}
                    style={{ cursor: "pointer" }}
                  >
                    <path
                      d={"M" + xx(x(p)) + " 275V" + yy(v)}
                      stroke={
                        p.id === selected
                          ? "#d27829"
                          : p.order
                            ? "#448878"
                            : "#377ea6"
                      }
                      strokeWidth={p.id === selected ? 3 : 1.5}
                    />
                    <circle
                      cx={xx(x(p))}
                      cy={yy(v)}
                      r={p.id === selected ? 5 : 3}
                      fill={
                        p.id === selected
                          ? "#d27829"
                          : p.order
                            ? "#448878"
                            : "#377ea6"
                      }
                    />
                    <path
                      d={"M" + xx(x(p)) + " 275V" + yy(v)}
                      stroke="transparent"
                      strokeWidth="12"
                    />
                    <title>
                      {p.sourceName} · {p.order ? "First reflection" : "Direct"}{" "}
                      · {x(p).toFixed(3)} ms · {v.toFixed(3)} dB ·{" "}
                      {p.surfaceNames.join(" / ")}
                    </title>
                  </g>
                );
              })}
            </g>
            <text x="335" y="325" textAnchor="middle" fill="#587083">
              {relative
                ? "Delay after earliest direct arrival"
                : "Geometric + explicit-channel arrival"}{" "}
              · ms
            </text>
          </svg>
          <p className="micro">
            Click a peak or route. Arrival time includes geometry and explicit
            channel delay; arbitrary filter group delay is not resolved.
            Exclusions hide complete paths and retain direct sound.
          </p>
          <label>
            Selected path
            <select
              aria-label="Selected native reflection"
              value={selected}
              onChange={(e) => setSelected(e.target.value)}
            >
              <option value="">Choose a peak or path…</option>
              {visible.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.order ? "Reflection" : "Direct"} · {p.sourceName} ·{" "}
                  {(p.arrivalS * 1000).toFixed(3)} ms ·{" "}
                  {p.surfaceNames.join(" / ")}
                </option>
              ))}
            </select>
          </label>
          {current && (
            <section className="native-early-selection">
              <strong>
                {current.order ? "First-order reflection" : "Direct sound"} ·{" "}
                {current.sourceName}
              </strong>
              <span>
                {current.lengthM.toFixed(4)} m ·{" "}
                {(current.arrivalS * 1000).toFixed(3)} ms ·{" "}
                {value(current, k)?.toFixed(3) ?? "Undefined level"} dB SPL
              </span>
              <span>
                {current.surfaceNames.join(" → ")}
                {current.groups.length
                  ? " · " + current.groups.join(" / ")
                  : ""}
              </span>
              <span>
                Incidence:{" "}
                {current.incidenceCosine === null
                  ? "Direct"
                  : (
                      (Math.acos(Math.min(1, current.incidenceCosine)) * 180) /
                      Math.PI
                    ).toFixed(2) + "°"}
              </span>
              <small>
                {currentBoundary &&
                  (currentBoundary.name ||
                    {
                      "rigid-pressure-plus-one": "Rigid pressure reflection +1",
                      "sqrt-one-minus-alpha-zero-phase-assumption":
                        "Material absorption · zero phase assumption",
                      "complex-pressure": "Complex material pressure response",
                    }[currentBoundary.model] ||
                    currentBoundary.model)}
              </small>
              {currentSource && (
                <small>
                  Source model:{" "}
                  {currentSource.processing.model === "ideal_point"
                    ? `Ideal omnidirectional point · ${currentSource.processing.referenceSplDb} dB SPL at ${currentSource.processing.referenceDistanceM} m`
                    : "Imported complex omnidirectional point response"}
                </small>
              )}
            </section>
          )}
        </div>
        <div
          className="native-early-scene"
          onPointerDownCapture={(e) => {
            pathHit.current = false;
            drag.current = { x: e.clientX, y: e.clientY, drag: e.button !== 0 };
          }}
          onPointerMoveCapture={(e) => {
            if (
              drag.current &&
              Math.hypot(
                e.clientX - drag.current.x,
                e.clientY - drag.current.y,
              ) > 5
            )
              drag.current.drag = true;
          }}
          onPointerUpCapture={(e) => {
            if (
              !engine ||
              !drag.current ||
              drag.current.drag ||
              !pathGroup.current
            )
              return;
            const rect = engine.renderer.domElement.getBoundingClientRect();
            if (e.clientY < rect.top) return;
            const ray = new THREE.Raycaster();
            ray.params.Line = { threshold: 0.12 };
            ray.setFromCamera(
              new THREE.Vector2(
                ((e.clientX - rect.left) / rect.width) * 2 - 1,
                (-(e.clientY - rect.top) / rect.height) * 2 + 1,
              ),
              engine.camera,
            );
            const hit = ray
              .intersectObjects(pathGroup.current.children, true)
              .find((h) => h.object.userData.pathId);
            if (hit) {
              pathHit.current = true;
              setSelected(hit.object.userData.pathId);
            }
          }}
        >
          <label className="check">
            <input
              type="checkbox"
              checked={allPaths}
              onChange={(e) => setAllPaths(e.target.checked)}
            />
            {visible.length > 1000
              ? "Show first 1,000 visible routes"
              : "Show all visible routes"}
          </label>
          <NativeScene
            client={client}
            project={sceneProject}
            onPick={(id) => {
              if (pathHit.current) return;
              const p = visible.find((p) => p.surfaceIds.includes(id));
              if (p) setSelected(p.id);
            }}
            onReady={setEngine}
          />
        </div>
      </div>
      {raw && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Path</th>
              <th>Surface / group</th>
              <th>Length · m</th>
              <th>Arrival · ms</th>
              <th>Real · Pa</th>
              <th>Imaginary · Pa</th>
            </tr>
          </thead>
          <tbody>
            {visible.map((p) => (
              <tr
                key={p.id}
                onClick={() => setSelected(p.id)}
                className={p.id === selected ? "selected" : ""}
              >
                <td>
                  {p.order ? "Reflection" : "Direct"} · {p.sourceName}
                </td>
                <td>
                  {p.surfaceNames.join(" / ")} · {p.groups.join(" / ")}
                </td>
                <td>{p.lengthM}</td>
                <td>{p.arrivalS * 1000}</td>
                <td>{p.realPa[k]}</td>
                <td>{p.imaginaryPa[k]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="native-early-toolbar">
        <label>
          Inspection name
          <input
            aria-label="Reflection inspection name"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </label>
        <button disabled={saving} onClick={() => void save()}>
          Save reflection inspection
        </button>
      </div>
      <details>
        <summary>Calculation and interpretation</summary>
        <p>{bundle.scope}</p>
        <p>
          Haas is the optional approximate assignment curve (0–100 ms after
          direct); it is not an echo audibility or EN compliance verdict.
        </p>
        <pre>
          {JSON.stringify(
            {
              settings: bundle.settings,
              diagnostics: bundle.diagnostics,
              provenance: dataset.provenance,
            },
            null,
            2,
          )}
        </pre>
      </details>
    </div>
  );
}
