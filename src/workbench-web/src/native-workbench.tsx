import { LifecycleModal } from "./lifecycle-ui";
import { createPortal } from "react-dom";
import {
  activatePanelDocument,
  setActivePanelDocument,
} from "./panel-document";
import { NativeViewportToolbar } from "./native-viewport-toolbar";
import { NativeSourceProcessing } from "./native-source-processing";
import { NativeDirectCalculate } from "./native-direct-calculate";
import { desktop, desktopSave, useDesktopMenus } from "./desktop-bridge";
import { ApplicationMenuButton } from "./compact-chrome";
import { nativeApplicationMenus, nativeMenuRows } from "./native-menus";
import { NativeActivity } from "./native-activity";
import { NativeReferenceHelp } from "./native-reference-help";
import { NativeHumanAcceptance } from "./native-human-acceptance";
import "./native-acceptance.css";
import { t, useNativeLanguage } from "./native-i18n";
import { defaultNativeView, saveNativeView } from "./native-view-preferences";
import { NativeWorkspaceTools } from "./native-workspace-tools";
import { NativeScenarios } from "./native-study-ui";
import type { ResultMode } from "./workbench-chrome";
import { calculationScope, scopeProblems } from "./native-calculation-scope";
import type { CalculationScope } from "./native-contract.generated";
import {
  NativeActorDraft,
  NativeNewProject,
  NativeGeometryIntake,
  NativeSaveAs,
  NativeProjectManager,
  NativeCopyDialog,
  NativeBalloonImport,
  NativeUnsavedReview,
  NativeOriginals,
  type ActorRequest,
} from "./native-authoring-ui";
import { pendingDrafts, useDraftRegistration } from "./drafts";
import { NativeCadImport } from "./native-cad-import";
import { workbenchMenu } from "./workbench-menus";
import { ContextMenu } from "./context-menu";
import { NativeMaterialBrowser } from "./native-material-browser";
import { ModelRibbon, CalculationRibbon } from "./workbench-chrome";
import {
  NativeCalculate,
  type NativeCalculationSection,
} from "./native-calculate";
import { useNativeModelShortcuts } from "./native-model-shortcuts";
import { NativeModelChecks } from "./native-model-checks";
import { NativeExamples } from "./native-examples";
import { NativeBulkProperties } from "./native-bulk-properties";
import { NativeRoomProperties } from "./native-room-properties";
import { NativeProjectOverview } from "./native-project-overview";
import { NativeProjectTree } from "./native-project-tree";
import React, { useEffect, useRef, useState } from "react";
import {
  NativeClient,
  type ProjectSnapshot,
  type MethodCapability,
  type Job,
  type EntityRef,
} from "./native-client";
import type {
  CalculationRequest,
  SavedCopy,
  Scalar,
} from "./native-contract.generated";
import { NativeScene, type NativeDisplayOptions } from "./native-scene";
import { NativeInputEditor } from "./native-input-editor";
import { NativeResults } from "./native-results";
import {
  NativeJobProgress,
  jobHasResults,
  jobStatusLabel,
} from "./native-job-progress";
import { Icon, Button } from "./components";
import { DockablePanel, usePanels } from "./docking";
import { NativeWorksheet } from "./native-worksheet";
import type { SceneEngine } from "./scene";
import {
  objectSelectionIntent,
  type SelectionIntent,
} from "./selection-gestures";
const terminal = (s: string) =>
  ["succeeded", "failed", "cancelled", "interrupted"].includes(s);
const assigned = (p: ProjectSnapshot) => {
  const a = p.selection.map(
    (r) =>
      p.entities
        .find((e) => e.ref.entityId === r.entityId)
        ?.properties.find((v) => v.spec.key === "idmat")?.value,
  );
  return a.length && a.every((v) => v === a[0]) ? String(a[0] ?? "") : "";
};
export function NativeWorkbench({ onExit }: { onExit: () => void }) {
  useNativeLanguage();
  const [desktopInitialized, setDesktopInitialized] = useState(false);
  const [client] = useState(() => new NativeClient()),
    [connected, setConnected] = useState(false),
    [project, setProject] = useState<ProjectSnapshot | null>(null),
    [caps, setCaps] = useState<MethodCapability[]>([]),
    [jobs, setJobs] = useState<Job[]>([]),
    [workspace, setWorkspace] = useState("model"),
    [commandBusy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [message, setMessage] = useState(""),
    [material, setMaterial] = useState(""),
    [bands, setBands] = useState<string[]>([]),
    [settings, setSettings] = useState<Record<string, Scalar>>({}),
    [jobId, setJob] = useState(""),
    [menu, setMenu] = useState(""),
    [examples, setExamples] = useState<
      {
        name: string;
        assetId: string;
        url: string;
      }[]
    >([]);
  const panels = usePanels(),
    [scene, setScene] = useState<SceneEngine | null>(null),
    [filter, setFilter] = useState(""),
    [help, setHelp] = useState(false),
    [preparingRun, setPreparingRun] = useState(false);
  const [measurePoints, setMeasurePoints] = useState<number[][]>([]),
    [splitView, setSplitView] = useState(false);
  const [resultsVisited, setResultsVisited] = useState(false),
    [activityOpen, setActivityOpen] = useState(false),
    [calculationFocus, setCalculationFocus] =
      useState<NativeCalculationSection>("outputs"),
    [outputIds, setOutputIds] = useState<string[]>([]),
    [menuPosition, setMenuPosition] = useState({ x: 16, y: 54 }),
    [command, setCommand] = useState(""),
    [contextMenu, setContextMenu] = useState<{
      x: number;
      y: number;
      ids: string[];
    } | null>(null),
    [selectionFilter, setSelectionFilter] = useState("all"),
    [display, setDisplay] = useState<NativeDisplayOptions>(defaultNativeView);
  const [specialistBusy, setSpecialistBusy] = useState(false);
  const [roomBusy, setRoomBusy] = useState(false);
  const busy = commandBusy || roomBusy || specialistBusy;
  const [sideTarget, setSideTarget] = useState<HTMLDivElement | null>(null);
  const sideChoices = [
    { id: "native-properties" as const, label: "Properties" },
    { id: "room" as const, label: "Room Properties" },
    { id: "materials" as const, label: "Materials" },
  ];
  const nativeDockId =
    panels.right === "room" || panels.right === "materials"
      ? panels.right
      : "native-properties";
  const nativeDockLayout = panels.layout[nativeDockId];
  const [modelChecks, setModelChecks] = useState(false);
  const [modelIssueEdges, setModelIssueEdges] = useState<[number,number,number][][]>([]);
  useEffect(() => setModelIssueEdges([]), [project?.context.documentId, project?.context.revision]);
  const [exampleManager, setExampleManager] = useState(false);
  const [acceptance, setAcceptance] = useState(false);
  const [referenceHelp, setReferenceHelp] = useState<"about" | "manual" | null>(
    null,
  );
  const [cadImport, setCadImport] = useState(false),
    [specialist, setSpecialist] = useState<string | null>(null);
  const openSpecialist = (name: string) => {
    if (draftGuard()) {
      if (name === "room") panels.show("room");
      else setSpecialist(name);
    }
  };
  const [scenarioManager, setScenarioManager] = useState(false),
    [resultMode, setResultMode] = useState<ResultMode>("single");
  const [actor, setActor] = useState<ActorRequest | null>(null),
    [lifecycle, setLifecycle] = useState<
      | "new"
      | "room"
      | "geometry"
      | "saveas"
      | "legacy"
      | "recent"
      | "recovery"
      | "copy"
      | "balloon"
      | "originals"
      | null
    >(null),
    [balloonTarget, setBalloonTarget] = useState(""),
    [unsaved, setUnsaved] = useState(false),
    [placement, setPlacement] = useState<
      | {
          z: number;
          onPick: (p: [number, number, number]) => void;
        }
      | undefined
    >();
  const [scope, setScope] = useState<CalculationScope>({
      sourceIds: [],
      receiverIds: [],
    }),
    [scopeLoading, setScopeLoading] = useState(false);
  const fitNativeSelection = useRef<((ids: string[]) => void) | null>(null);
  const actorSerial = useRef(0),
    leaveResolver = useRef<((value: boolean) => void) | null>(null);
  const [calculateMode, setCalculateMode] = useState("spps"),
    [processingOpen, setProcessingOpen] = useState(false);
  const upload = useRef<HTMLInputElement>(null),
    cap = caps[0],
    source = project?.entities.filter((e) => e.ref.kind === "source") || [],
    receivers =
      project?.entities.filter((e) =>
        ["point_receiver", "surface_receiver"].includes(e.ref.kind),
      ) || [],
    surfaces = project?.entities.filter((e) => e.ref.kind === "surface") || [],
    materials =
      project?.entities.filter((e) => e.ref.kind === "material") || [],
    selected = surfaces.filter((e) =>
      project?.selection.some((r) => r.entityId === e.ref.entityId),
    ),
    entity = project?.entities.find(
      (e) =>
        project.selection.length === 1 &&
        project.selection[0].entityId === e.ref.entityId,
    );
  const outputDomains = (cap?.outputs || [])
    .filter((o) =>
      project?.entities.some(
        (e) =>
          e.ref.kind ===
            (o.receiverDomain === "point"
              ? "point_receiver"
              : "surface_receiver") &&
          !e.properties.some(
            (p) =>
              ["enable", "enabled"].includes(p.spec.key) && p.value === false,
          ),
      ),
    )
    .map((o) => o.outputId);
  const previousOutputDomains = useRef<{ documentId?: string; ids: string[] }>({
    ids: [],
  });
  useEffect(() => {
    const previous = previousOutputDomains.current,
      changedDocument = previous.documentId !== project?.context.documentId,
      added = outputDomains.filter((id) => !previous.ids.includes(id));
    previousOutputDomains.current = {
      documentId: project?.context.documentId,
      ids: outputDomains,
    };
    setOutputIds((old) =>
      changedDocument
        ? outputDomains
        : [
            ...old.filter((id) => outputDomains.includes(id)),
            ...added.filter((id) => !old.includes(id)),
          ],
    );
  }, [project?.context.documentId, outputDomains.join(",")]);
  const draftGuard = (allowCalculation = false) => {
    const drafts = pendingDrafts().filter(
      (d) =>
        d.id.startsWith("native-") &&
        (!allowCalculation || d.id !== "native-calculation"),
    );
    if (drafts.length) {
      setMessage("Apply or discard " + drafts[0].label + " before continuing.");
      const owner = drafts[0].owner;
      panels.show(
        owner === "room" || owner === "materials" ? owner : "native-properties",
      );
      setTimeout(() => drafts[0].edit(), 0);
      return false;
    }
    return true;
  };
  const canLeave = async () => {
    if (!draftGuard(true)) return false;
    if (!project?.dirty && !calculationDirty) return true;
    setUnsaved(true);
    return new Promise<boolean>((resolve) => {
      leaveResolver.current = resolve;
    });
  };
  const resolveLeave = (value: boolean) => {
    setUnsaved(false);
    leaveResolver.current?.(value);
    leaveResolver.current = null;
  };
  const perform = async <T,>(fn: () => Promise<T>) => {
    if (busy) throw Error("A native command is still running");
    setBusy(true);
    setError("");
    try {
      return await fn();
    } finally {
      setBusy(false);
    }
  };
  const beginActor = (
    kind: ActorRequest["kind"],
    line = false,
    tab?: string,
  ) => {
    if (!draftGuard()) return;
    setActor({ kind, line, tab, serial: ++actorSerial.current });
    panels.show("native-properties");
    setPlacement(undefined);
  };
  const beginLifecycle = (mode: NonNullable<typeof lifecycle>) => {
    if (!draftGuard(["saveas", "legacy", "recent", "recovery"].includes(mode)))
      return;
    setLifecycle(mode);
  };
  const methodProperties =
    project?.entities.find((e) => e.ref.entityId === cap?.methodEntity.entityId)
      ?.properties || [];
  // Availability may shrink after an actor or directivity edit. Compare drafts
  // with the supported saved selection, so derived pruning does not invent an edit.
  const availableBandIds = new Set(
    cap?.frequencies.kind === "bands"
      ? cap.frequencies.axis.bands.map((b) => b.id)
      : [],
  );
  const storedBands = methodProperties
    .filter((p) => p.spec.key.startsWith("bands.") && p.value === true)
    .map((p) => "band-" + p.spec.key.slice(6))
    .filter((id) => availableBandIds.has(id));
  const savedScope = project ? calculationScope(project) : scope,
    scopeDirty =
      scope.sourceIds.slice().sort().join(",") !==
        savedScope.sourceIds.slice().sort().join(",") ||
      scope.receiverIds.slice().sort().join(",") !==
        savedScope.receiverIds.slice().sort().join(",");
  const supportedDraftBands = bands.filter((id) => availableBandIds.has(id));
  const calculationDirty =
    !!project &&
    !!cap &&
    (scopeDirty ||
      cap.settings.some(
        (s) =>
          settings[s.key] !==
          methodProperties.find((p) => p.spec.key === s.key)?.value,
      ) ||
      supportedDraftBands.length !== storedBands.length ||
      supportedDraftBands.some((b) => !storedBands.includes(b)));
  useDraftRegistration("native-calculation", calculationDirty, {
    label: "calculation settings",
    discard: () => {
      if (project) setScope(calculationScope(project));
      setBands(storedBands);
      setSettings(
        Object.fromEntries(
          (cap?.settings || []).map((s) => [
            s.key,
            methodProperties.find((p) => p.spec.key === s.key)?.value ?? null,
          ]),
        ),
      );
    },
    edit: () => {
      setWorkspace("calculate");
      setCalculationFocus("method");
    },
  });
  const act = async (fn: () => Promise<unknown>) => {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError((e as Error).message);
      setMessage("");
    } finally {
      setBusy(false);
    }
  };
  const accept = async (p: ProjectSnapshot) => {
    setProject(p);
    setScope(calculationScope(p));
    setMaterial(assigned(p));
    const cs = await client.command<MethodCapability[]>(
      "engine.list",
      {},
      p.context,
    );
    setCaps(cs);
    const m = p.entities.find(
        (e) => e.ref.entityId === cs[0]?.methodEntity.entityId,
      ),
      props = m?.properties || [];
    setBands(
      props
        .filter((p) => p.spec.key.startsWith("bands.") && p.value === true)
        .map((p) => "band-" + p.spec.key.slice(6))
        .filter(
          (id) =>
            cs[0]?.frequencies.kind === "bands" &&
            cs[0].frequencies.axis.bands.some((b) => b.id === id),
        ),
    );
    setSettings(
      Object.fromEntries(
        (cs[0]?.settings || []).map((spec) => [
          spec.key,
          props.find((p) => p.spec.key === spec.key)?.value ?? null,
        ]),
      ),
    );
  };
  useEffect(() => {
    client
      .connect()
      .then(async () => {
        setConnected(true);
        const state = await (await client.request("/api/v1/state")).json();
        if (state.project) await accept(state.project);
        setJobs(state.jobs);
        setExamples(await (await client.request("/api/v1/examples")).json());
      })
      .finally(() => setDesktopInitialized(true))
      .catch((e) =>
        setError(
          "Open through the Python service: python3 I-Simpa/scripts/run_native_web.py → http://127.0.0.1:4188/?native=1. " +
            String(e),
        ),
      );
  }, []);
  useEffect(() => {
    if (!project) return;
    let cancelled = false;
    setScopeLoading(true);
    client
      .command<MethodCapability[]>("engine.list", { scope }, project.context)
      .then((cs) => {
        if (!cancelled) {
          setCaps(cs);
          const f = cs[0]?.frequencies;
          if (f?.kind === "bands")
            setBands((old) =>
              old.filter((id) => f.axis.bands.some((b) => b.id === id)),
            );
        }
      })
      .catch((e) => {
        if (!cancelled) setError((e as Error).message);
      })
      .finally(() => {
        if (!cancelled) setScopeLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [
    project?.context.documentId,
    project?.context.revision,
    JSON.stringify(scope),
  ]);
  useEffect(() => {
    if (workspace === "results") setResultsVisited(true);
  }, [workspace]);
  useEffect(() => {
    if (!contextMenu) return;
    const close = (e: PointerEvent) => {
      if (
        !(e.target instanceof Element) ||
        !e.target.closest(".native-context-menu")
      )
        setContextMenu(null);
    };
    document.addEventListener("pointerdown", close);
    return () => document.removeEventListener("pointerdown", close);
  }, [contextMenu]);
  useEffect(() => {
    if (!menu) return;
    const close = (e: PointerEvent) => {
      if (
        !(e.target instanceof Element) ||
        !e.target.closest(
          ".native-baseline-menu,.menu-button,.command-menu-trigger",
        )
      )
        setMenu("");
    };
    document.addEventListener("pointerdown", close);
    return () => document.removeEventListener("pointerdown", close);
  }, [menu]);
  const activeJobs = jobs.filter((j) => !terminal(j.state)),
    progressJob = activeJobs.find((j) => j.state !== "queued") || activeJobs[0],
    runBlocked =
      busy ||
      scopeLoading ||
      !bands.length ||
      !outputIds.length ||
      cap?.availability !== "available" ||
      (!!project && scopeProblems(project, scope, outputIds).length > 0);
  const openActivity = () => {
    setActivityOpen(true);
    panels.float("job");
  };
  const activeJobIds = jobs
    .filter((j) => !terminal(j.state))
    .map((j) => j.jobId)
    .join(",");
  useEffect(() => {
    if (!activeJobIds) return;
    let stopped = false,
      timer: ReturnType<typeof setTimeout>;
    const ids = activeJobIds.split(",");
    const poll = async () => {
      try {
        const next = await Promise.all(
          ids.map((jobId) => client.command<Job>("job.get", { jobId })),
        );
        if (stopped) return;
        setJobs((old) =>
          old.map((j) => next.find((n) => n.jobId === j.jobId) || j),
        );
        if (next.some((j) => terminal(j.state))) {
          const state = await (await client.request("/api/v1/state")).json();
          if (!stopped && state.project)
            setProject((old) =>
              old && old.context.projectId === state.project.context.projectId
                ? { ...old, dirty: state.project.dirty }
                : old,
            );
        }
        setConnected(true);
      } catch (e) {
        if (stopped) return;
        setConnected(false);
        setError(
          "Connection lost. The calculation may still be running. Reconnecting…",
        );
        try {
          await client.connect();
          const state = await (await client.request("/api/v1/state")).json();
          if (stopped) return;
          if (state.project) await accept(state.project);
          if (stopped) return;
          setJobs(state.jobs);
          setConnected(true);
          setError("");
        } catch {
          /* Retain the last observed progress while the connection is unavailable. */
        }
      } finally {
        if (!stopped) timer = setTimeout(poll, 1000);
      }
    };
    timer = setTimeout(poll, 250);
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [activeJobIds]);
  const open = async (assetId: string) => {
    await accept(
      await client.command<ProjectSnapshot>("project.open", { assetId }),
    );
    setWorkspace("model");
    setMenu("");
    const state = await (await client.request("/api/v1/state")).json();
    setJobs(state.jobs);
    setJob("");
    setMessage(
      "Opened original safely. Save creates a separate .isimpa study.",
    );
  };
  const pick = (id: string, intent: SelectionIntent) => {
    if (!project || busy || !draftGuard()) return;
    void act(async () => {
      const old = project.selection.map((r) => r.entityId),
        next =
          intent === "replace"
            ? [id]
            : intent === "remove"
              ? old.filter((r) => r !== id)
              : intent === "toggle"
                ? old.includes(id)
                  ? old.filter((r) => r !== id)
                  : [...old, id]
                : [...new Set([...old, id])],
        refs = next.map(
          (id) => project.entities.find((e) => e.ref.entityId === id)!.ref,
        );
      const accepted = await client.command<{
        selectionRevision: number;
        entities: EntityRef[];
      }>(
        "selection.set",
        {
          expectedSelectionRevision: project.selectionRevision,
          entities: refs,
        },
        project.context,
      );
      const p = {
        ...project,
        selectionRevision: accepted.selectionRevision,
        selection: accepted.entities,
      };
      setProject(p);
      setMaterial(assigned(p));
    });
  };
  const pickMany = async (ids: string[], intent: SelectionIntent) => {
    if (!project || busy || !draftGuard()) return false;
    let selected = false;
    await act(async () => {
      const old = project.selection.map((r) => r.entityId),
        next =
          intent === "replace"
            ? ids
            : intent === "remove"
              ? old.filter((id) => !ids.includes(id))
              : intent === "toggle"
                ? old
                    .filter((id) => !ids.includes(id))
                    .concat(ids.filter((id) => !old.includes(id)))
                : [...new Set([...old, ...ids])];
      const accepted = await client.command<{
        selectionRevision: number;
        entities: EntityRef[];
      }>(
        "selection.set",
        {
          expectedSelectionRevision: project.selectionRevision,
          entities: next.map(
            (id) => project.entities.find((e) => e.ref.entityId === id)!.ref,
          ),
        },
        project.context,
      );
      const p = {
        ...project,
        selectionRevision: accepted.selectionRevision,
        selection: accepted.entities,
      };
      setProject(p);
      setMaterial(assigned(p));
      selected = true;
    });
    return selected;
  };
  const configure = async () => {
    if (!project || !cap) throw Error("Open a native project");
    const accepted = await client.command<ProjectSnapshot>(
      "method.configure",
      {
        method: cap.methodEntity,
        settings: cap.settings.map((s) => ({
          key: s.key,
          value: settings[s.key],
        })),
        requestedBandIds: bands,
        scope,
      },
      project.context,
    );
    setProject(accepted);
    return accepted;
  };
  const run = async (retry?: Job) => {
    if (!project || !cap || !draftGuard(true)) return;
    const problems = scopeProblems(project, scope, outputIds);
    if (problems.length) throw Error(problems.join(" "));
    setPreparingRun(true);
    try {
      setMessage("Preparing current inputs and generating a fresh mesh…");
      const accepted = await configure(),
        manifests = await client.command<MethodCapability[]>(
          "engine.list",
          { scope },
          accepted.context,
        );
      setCaps(manifests);
      const active = manifests[0];
      if (active.availability !== "available")
        throw Error(active.reason || "Native capability unavailable");
      const request: CalculationRequest = {
        requestId: crypto.randomUUID(),
        context: accepted.context,
        requestedBandIds: bands,
        methods: [
          {
            configurationId: "native-spps",
            capabilityId: active.capabilityId,
            capabilityVersion: active.capabilityVersion,
            outputIds: outputIds.filter((id) =>
              active.outputs.some(
                (o) => o.outputId === id && o.availability === "available",
              ),
            ),
            sourceIds: scope.sourceIds,
            receiverIds: scope.receiverIds,
            settings: cap.settings.map((s) => ({
              key: s.key,
              value: settings[s.key],
            })),
          },
        ],
      };
      const job = await client.command<Job>(
        retry ? "job.retry" : "job.submit",
        retry ? { jobId: retry.jobId, mode: "current", request } : { request },
        accepted.context,
      );
      setJobs((old) => [...old, job]);
      setProject((old) =>
        old && old.context.projectId === job.capture.context.projectId
          ? { ...old, dirty: true }
          : old,
      );
      setJob(job.jobId);
      setMessage(
        scope.sourceIds.length > 1
          ? "One combined run created for " +
              scope.sourceIds.length +
              " sources."
          : "Run created with captured inputs.",
      );
    } finally {
      setPreparingRun(false);
    }
  };
  const save = async (force = false) => {
    if (!project || !draftGuard(true)) return false;
    const p = await configure();
    if (desktop()) {
      const r = await desktopSave(p.context, p.name, force);
      if (r.cancelled) return false;
      await accept(r.project!);
      setMessage("Saved " + r.path);
      setMenu("");
      return true;
    }
    const saved = await client.command<SavedCopy>(
      "project.save",
      {},
      p.context,
    );
    await client.download(saved.asset);
    setProject({ ...p, dirty: saved.dirty });
    setMessage(
      "Saved " +
        saved.asset.name +
        " with scenarios, captured runs, comparisons and reports.",
    );
    setMenu("");
    return true;
  };
  const loadSnapshot = async (p: ProjectSnapshot) => {
    await accept(p);
    setActor(null);
    setPlacement(undefined);
    setWorkspace("model");
    setResultsVisited(false);
    setJob("");
    setDisplay((d) => ({ ...d, hiddenIds: [] }));
    const state = await (await client.request("/api/v1/state")).json();
    setJobs(state.jobs);
  };
  const openFile = async (file: File) => {
    if (!(await canLeave())) return;
    await act(async () => {
      const a = await client.upload(file);
      await open(a.assetId);
      setActor(null);
      setPlacement(undefined);
      setResultsVisited(false);
      setDisplay((d) => ({ ...d, hiddenIds: [] }));
    });
  };
  const activateScenario = async (scenarioId: string) => {
    if (!project || !draftGuard()) return;
    const previous = workspace;
    await loadSnapshot(
      await client.command<ProjectSnapshot>(
        "scenario.activate",
        { scenarioId },
        project.context,
      ),
    );
    setWorkspace(previous === "results" ? "model" : previous);
  };
  const updateStudy = (p: ProjectSnapshot) => setProject(p);
  const copySelection = () => beginLifecycle("copy");
  const canCopy =
    !!project &&
    !project.readOnly &&
    !!project.selection.length &&
    project.selection.every((r) =>
      ["source", "point_receiver", "surface_receiver"].includes(r.kind),
    );
  useEffect(() => {
    const before = (e: BeforeUnloadEvent) => {
      if (
        project?.dirty ||
        pendingDrafts().some((d) => d.id.startsWith("native-"))
      ) {
        e.preventDefault();
        e.returnValue = "";
      }
    };
    window.addEventListener("beforeunload", before);
    return () => window.removeEventListener("beforeunload", before);
  }, [project?.dirty]);
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (!(e.metaKey || e.ctrlKey)) return;
      const k = e.key.toLowerCase();
      if (!["s", "o", "z"].includes(k)) return;
      if (
        k === "z" &&
        (
          ((e as KeyboardEvent & { panelTarget?: HTMLElement }).panelTarget ||
            e.target) as HTMLElement
        )?.closest?.('input,textarea,select,[contenteditable="true"]')
      )
        return;
      e.preventDefault();
      e.stopPropagation();
      if (k === "o") {
        if (draftGuard()) upload.current?.click();
      } else if (k === "s") void act(save);
      else if (project && draftGuard())
        void act(async () =>
          accept(
            await client.command(
              e.shiftKey ? "project.redo" : "project.undo",
              {},
              project.context,
            ),
          ),
        );
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [project, busy, settings, bands]);
  const treeButton = (e: ProjectSnapshot["entities"][number]) => (
    <button
      key={e.ref.entityId}
      data-native-entity={e.ref.entityId}
      className={
        project?.selection.some((r) => r.entityId === e.ref.entityId)
          ? "active"
          : ""
      }
      disabled={busy}
      hidden={!!filter && !e.label.toLowerCase().includes(filter.toLowerCase())}
      onClick={(event) =>
        pick(
          e.ref.entityId,
          objectSelectionIntent(
            [e.ref.entityId],
            project?.selection.map((r) => r.entityId) || [],
            event,
          ),
        )
      }
    >
      {e.label}
    </button>
  );
  const settingLabel: Record<string, string> = {
    nbparticules: "Particles per source",
    duree_simulation: "Response window · s",
    pasdetemps: "Time step · s",
    random_seed: "Random seed",
    computation_method: "SPPS calculation mode",
    trans_epsilon: "Particle extinction · 10⁻ⁿ",
    rayon_recepteurp: "Receiver radius · m",
    surf_receiv_method: "Mapping quantity",
  };
  const editablePosition =
    !project?.readOnly &&
    ((!!entity &&
      ((["source", "point_receiver"].includes(entity.ref.kind) &&
        entity.properties.some(
          (p) => p.spec.key === "position.x" && !p.spec.readOnly,
        )) ||
        (entity.ref.kind === "fitting_zone" &&
          entity.properties.some((p) => p.spec.key === "ba.x")) ||
        (entity.ref.kind === "surface_receiver" &&
          !!entity.mappingPolygonM))) ||
      (selected.length > 0 &&
        selected.every((e) =>
          e.properties.some(
            (p) => p.spec.key === "geometry.editable" && p.value === true,
          ),
        )));
  const showProperties = () => panels.show("native-properties");
  const nativeUndo = (redo = false) =>
    project &&
    draftGuard() &&
    void act(async () =>
      accept(
        await client.command(
          redo ? "project.redo" : "project.undo",
          {},
          project.context,
        ),
      ),
    );
  const moveSelection = () => {
    if (!editablePosition) {
      setMessage("Select editable objects to move.");
      return;
    }
    openSpecialist("transform");
  };
  const specialistActions = [
    "method-configurations",
    "region-tools",
    "store-set",
    "mapping-properties",
    "named-views",
    "classical",
    "groups",
    "geometry-tools",
    "update-geometry",
    "room",
    "libraries",
    "meshing",
    "extensions",
    "result-catalog",
    "chart-tools",
    "parameter-studies",
    "preferences",
    "fitting-zone",
    "volume",
    "mapping-from-surfaces",
    "transform",
    "receiver-properties",
    "scene-binding",
    "geometry-protection",
  ];
  const bindings: Record<string, (() => void) | undefined> = {
    ...Object.fromEntries(
      (project?.userTools || [])
        .filter((t) => t.hook === "manual")
        .map((tool) => [
          "user-tool:" + tool.id,
          () =>
            void act(async () => {
              if (project)
                await accept(
                  await client.command<ProjectSnapshot>(
                    "workspace.apply",
                    { action: "execute-tool", ids: [tool.id] },
                    project.context,
                  ),
                );
              setSpecialist("extensions");
            }),
        ]),
    ),
    signals: project ? () => setProcessingOpen(true) : undefined,
    ...Object.fromEntries(
      specialistActions.map((id) => [
        id,
        project ? () => openSpecialist(id) : undefined,
      ]),
    ),
    "cad-layout": project ? () => setCadImport(true) : undefined,
    "original-imports": project ? () => beginLifecycle("originals") : undefined,
    scenarios: project
      ? () => {
          if (draftGuard()) setScenarioManager(true);
        }
      : undefined,
    "new-project": () =>
      void canLeave().then((ok) => {
        if (ok) setLifecycle("new");
      }),
    projects: () =>
      desktop() ? void desktopOpen(undefined, true) : beginLifecycle("recent"),
    recovery: () => beginLifecycle("recovery"),
    "import-geometry": project
      ? () => {
          if (!draftGuard()) return;
          setSpecialist("geometry-import");
        }
      : undefined,
    "native-project": connected
      ? () => (desktop() ? void desktopOpen() : upload.current?.click())
      : undefined,
    open: connected
      ? () => (desktop() ? void desktopOpen() : upload.current?.click())
      : undefined,
    save: project && !project.readOnly ? () => void act(save) : undefined,
    "save-as":
      project && !project.readOnly
        ? () =>
            desktop() ? void act(() => save(true)) : beginLifecycle("saveas")
        : undefined,
    "export-legacy": project ? () => beginLifecycle("legacy") : undefined,
    "new-source": project ? () => beginActor("source") : undefined,
    "source-line": project ? () => beginActor("source", true) : undefined,
    "import-sources": project
      ? () => beginActor("source", false, "import")
      : undefined,
    "point-receiver": project ? () => beginActor("point_receiver") : undefined,
    array: project ? () => beginActor("point_receiver", true) : undefined,
    "plan-receiver": project ? () => beginActor("surface_receiver") : undefined,
    "create-room":
      project && !project.geometry ? () => beginLifecycle("room") : undefined,
    copy: canCopy ? copySelection : undefined,
    delete: canCopy
      ? () => {
          if (draftGuard() && project)
            void act(async () =>
              accept(
                await client.command<ProjectSnapshot>(
                  "entity.delete",
                  { entities: project.selection },
                  project.context,
                ),
              ),
            );
        }
      : undefined,
    similar:
      project && entity
        ? () =>
            pickMany(
              project.entities
                .filter(
                  (e) =>
                    e.ref.kind === entity.ref.kind &&
                    (entity.ref.kind !== "surface" ||
                      e.properties.find((p) => p.spec.key === "idmat")
                        ?.value ===
                        entity.properties.find((p) => p.spec.key === "idmat")
                          ?.value),
                )
                .map((e) => e.ref.entityId),
              "replace",
            )
        : undefined,
    undo: project?.canUndo ? () => nativeUndo() : undefined,
    redo: project?.canRedo ? () => nativeUndo(true) : undefined,
    "fit-selection": project?.selection.length
      ? () =>
          fitNativeSelection.current?.(project.selection.map((s) => s.entityId))
      : undefined,
    fit: () => scene?.fit(),
    properties: () =>
      panels.show(
        workspace === "calculate"
          ? "calculation"
          : workspace === "results"
            ? "result-details"
            : "native-properties",
      ),
    "project-panel": () =>
      panels.show(
        workspace === "calculate"
          ? "calculation-project"
          : workspace === "results"
            ? "run-history"
            : "project",
      ),
    "dock-left": () => {
      const id =
        workspace === "calculate"
          ? "calculation"
          : workspace === "results"
            ? "result-details"
            : nativeDockId;
      panels.set(id, { side: "left" });
      panels.dock(id);
    },
    "dock-right": () => {
      const id =
        workspace === "calculate"
          ? "calculation"
          : workspace === "results"
            ? "result-details"
            : nativeDockId;
      panels.set(id, { side: "right" });
      panels.dock(id);
    },
    "reference-data": () => openSpecialist("chart-tools"),
    "probe-panel": () => {
      setWorkspace("results");
      setTimeout(
        () => window.dispatchEvent(new Event("isimpa-native-show-values")),
        0,
      );
    },
    measure: () =>
      setMessage(
        "Shift+Alt-click two model points to measure their world distance.",
      ),
    "reset-panels": () => panels.reset(),
    "viewport-panel": () => panels.float("viewport"),
    table: () =>
      panels.set("worksheet", { open: !panels.layout.worksheet.open }),
    "job-panel": () => {
      setActivityOpen(true);
      panels.float("job");
    },
    material: () => panels.show("materials"),
    checks: () => setModelChecks(true),
    source: source.length
      ? () => {
          showProperties();
          if (entity?.ref.kind !== "source")
            pick(source[0].ref.entityId, "replace");
        }
      : undefined,
    examples: () => setExampleManager(true),
    acceptance: () => setAcceptance(true),
    help: () => setHelp(true),
    "offline-manual": () => setReferenceHelp("manual"),
    about: () => setReferenceHelp("about"),
    hide: project?.selection.length
      ? () =>
          setDisplay((d) => ({
            ...d,
            hiddenIds: [
              ...new Set([
                ...d.hiddenIds,
                ...project.selection.map((s) => s.entityId),
              ]),
            ],
          }))
      : undefined,
    isolate: project?.selection.length
      ? () =>
          setDisplay((d) => ({
            ...d,
            hiddenIds: project.entities
              .filter(
                (e) =>
                  !project.selection.some((s) => s.entityId === e.ref.entityId),
              )
              .map((e) => e.ref.entityId),
          }))
      : undefined,
    "view-pan": () => setDisplay((d) => ({ ...d, tool: "pan" })),
    "view-orbit": () => setDisplay((d) => ({ ...d, tool: "orbit" })),
    "view-zoom-in": () => scene?.zoom(1.2),
    "view-zoom-out": () => scene?.zoom(1 / 1.2),
    "view-split": () => setSplitView((v) => !v),
    "normal-visibility": () =>
      setDisplay((d) => ({ ...d, showNormals: !d.showNormals })),
    "aim-visibility": () => setDisplay((d) => ({ ...d, showAim: !d.showAim })),
    "faces-both": () => setDisplay((d) => ({ ...d, faceSide: "both" })),
    "faces-front": () => setDisplay((d) => ({ ...d, faceSide: "front" })),
    "faces-back": () => setDisplay((d) => ({ ...d, faceSide: "back" })),
    "faces-none": () => setDisplay((d) => ({ ...d, faceSide: "none" })),
    "lines-all": () => setDisplay((d) => ({ ...d, lines: "all" })),
    "lines-none": () => setDisplay((d) => ({ ...d, lines: "none" })),
    "lines-contour": () => setDisplay((d) => ({ ...d, lines: "contour" })),
    grid: () => setDisplay((d) => ({ ...d, grid: !d.grid })),
    "grid-xz": () => setDisplay((d) => ({ ...d, gridXZ: !d.gridXZ })),
    "grid-yz": () => setDisplay((d) => ({ ...d, gridYZ: !d.gridYZ })),
    "show-all": () => setDisplay((d) => ({ ...d, hiddenIds: [] })),
    screenshot: scene
      ? () => {
          const a = document.createElement("a");
          a.href = scene.exportViewImage(1600);
          a.download = "isimpa-model.png";
          a.click();
        }
      : undefined,
  };
  const menuOwner = useRef(document),
    contextOwner = useRef(document);
  const menuState = {
    native: true,
    tableVisible: panels.layout.worksheet.open,
    resultMode,
    userTools: project?.userTools,
  };
  const disabledMenuReason = (id: string) =>
    busy
      ? "Finish the current operation first."
      : !project &&
          ![
            "help",
            "offline-manual",
            "about",
            "new-project",
            "open",
            "projects",
            "recovery",
            "examples",
          ].includes(id)
        ? "Open a project first."
        : id === "undo"
          ? "No project edits to undo."
          : id === "redo"
            ? "No project edits to redo."
            : ["copy", "delete"].includes(id)
              ? "Select sources or receivers."
              : id === "fit-selection"
                ? "Select objects to frame."
                : id === "create-room"
                  ? "The project already has room geometry."
                  : "Unavailable in the current workspace or selection.";
  const applicationMenus = nativeApplicationMenus(
    workspace,
    menuState,
    (id) => !busy && !!bindings[id],
    t,
    disabledMenuReason,
  );
  const nativeMenusReady = useDesktopMenus(applicationMenus);
  const menuItems = (
    ["File", "Edit", "Create", "View", "Tools", "Help"].includes(menu)
      ? nativeMenuRows(menu, workspace, menuState)
      : workbenchMenu(menu, workspace, {
          native: true,
          tableVisible: panels.layout.worksheet.open,
        })
  ).concat(
    menu === "Display"
      ? [
          ["fit", "Zoom Extents", "fit"],
          ["view-split", "Split model view", "split"],
          ["view-pan", "Pan", "pan"],
          ["view-orbit", "Orbit", "rotate"],
          ["view-zoom-in", "Zoom in", "zoom"],
          ["view-zoom-out", "Zoom out", "zoom-out"],
          ["grid", "XY grid", "box"],
          ["grid-xz", "XZ grid", "box"],
          ["grid-yz", "YZ grid", "box"],
          ["faces-none", "Hide face fills", "hidden"],
          ["lines-all", "Show all triangle lines", "layers"],
          ["lines-none", "Hide surface lines", "hidden"],
          ["lines-contour", "Show contour lines", "layers"],
        ]
      : [],
  );
  useEffect(() => {
    document.title = project ? project.name + " — I-Simpa" : "I-Simpa";
  }, [project?.name]);
  useEffect(() => {
    if (
      !message ||
      !/^(Opened|Saved|Native material assignment applied|Calculation settings saved|First-order reflection run captured|Coherent direct run captured)/.test(
        message,
      )
    )
      return;
    const timer = setTimeout(() => setMessage(""), 5000);
    return () => clearTimeout(timer);
  }, [message]);
  const openNativeMenu = (
    name: string,
    event: React.MouseEvent<HTMLButtonElement>,
  ) => {
    const r = event.currentTarget.getBoundingClientRect();
    menuOwner.current = event.currentTarget.ownerDocument;
    setActivePanelDocument(menuOwner.current);
    setMenuPosition({ x: r.left, y: r.bottom + 4 });
    setMenu(menu === name ? "" : name);
  };
  const viewCommand = (value: string) => {
    const cmd = value.trim().toLowerCase();
    if (["fit", "zoom extents", "zoomextents", "z e"].includes(cmd))
      scene?.fit();
    else if (["select", "pan", "orbit", "zoom"].includes(cmd))
      setDisplay((d) => ({ ...d, tool: cmd as NativeDisplayOptions["tool"] }));
    else if (cmd === "move") moveSelection();
    else if (["properties", "property"].includes(cmd)) showProperties();
    else if (["material", "materials"].includes(cmd)) panels.show("materials");
    else if (cmd === "undo") nativeUndo();
    else if (cmd === "redo") nativeUndo(true);
    else if (["check", "checks"].includes(cmd)) setModelChecks(true);
    else if (cmd === "show all") setDisplay((d) => ({ ...d, hiddenIds: [] }));
    else
      setMessage(
        "This command is not connected to the native project service yet.",
      );
    setCommand("");
    setContextMenu(null);
  };
  useNativeModelShortcuts({
    workspace,
    busy,
    onCommand: (cmd) => {
      if (cmd === "command-input") {
        document.getElementById("native-command-input")?.focus();
        return;
      }
      if (cmd === "escape") {
        setContextMenu(null);
        setMenu("");
        setDisplay((d) => ({ ...d, tool: "select", chooseBehind: false }));
        if (draftGuard()) pickMany([], "replace");
        return;
      }
      if (cmd === "snap" || cmd === "grid") {
        setDisplay((d) => ({ ...d, [cmd]: !d[cmd] }));
        return;
      }
      if (cmd === "choose-behind") {
        setDisplay((d) => ({ ...d, chooseBehind: !d.chooseBehind }));
        return;
      }
      if (["select", "pan", "orbit", "zoom"].includes(cmd)) {
        viewCommand(cmd);
        return;
      }
      if (cmd === "move") {
        if (editablePosition) moveSelection();
        else setMessage("Select editable objects to move.");
        return;
      }
      if (cmd === "rotate") {
        if (project?.selection.length) openSpecialist("transform");
        else setMessage("Select objects to rotate.");
        return;
      }
      if (cmd === "fit-selection" && !project?.selection.length) {
        scene?.fit();
        return;
      }
      bindings[cmd]?.();
    },
  });
  async function desktopOpen(ticket?: string, recent = false) {
    if (!(await canLeave())) return;
    await act(async () => {
      const r = await desktop()!.request<ProjectSnapshot | { cancelled: true }>(
        recent ? "recent" : "open",
        ticket ? { ticket } : {},
      );
      if ("cancelled" in r) return;
      await loadSnapshot(r);
      setMessage("Opened original safely.");
    });
  }
  useEffect(() => {
    if (!desktop()) return;
    window.__isimpaDesktopState = () => ({
      dirty: !!project?.dirty || calculationDirty,
      drafts: pendingDrafts().filter(
        (d) => d.id.startsWith("native-") && d.id !== "native-calculation",
      ).length,
      busy,
      activeJobs: jobs.filter((j) => !terminal(j.state)).length,
    });
    window.__isimpaDesktopSaveForClose = () => perform(() => save());
    const handler = (event: Event) => {
      const d = (event as CustomEvent).detail;
      activatePanelDocument(d.panelId);
      const actionId =
        (
          {
            recent: "projects",
            saveas: "save-as",
            new: "new-project",
          } as Record<string, string>
        )[d.action] || d.action;
      const command = applicationMenus
        .flatMap((m) => m.items)
        .find((c) => c.id === actionId);
      if (command && !command.enabled) {
        setMessage(
          command.reason ||
            "Unavailable in the current workspace or selection.",
        );
        return;
      }
      switch (d.action) {
        case "open":
          void desktopOpen(d.ticket);
          break;
        case "recent":
        case "projects":
          void desktopOpen(undefined, true);
          break;
        case "save":
          void act(() => save());
          break;
        case "saveas":
        case "save-as":
          void act(() => save(true));
          break;
        case "new":
        case "new-project":
          bindings["new-project"]?.();
          break;
        default:
          bindings[d.action]?.();
      }
    };
    window.addEventListener("isimpa-desktop-action", handler);
    if (connected && desktopInitialized) {
      void desktop()!.request("ready");
      void desktop()!.request("state", {
        dirty: !!project?.dirty || calculationDirty,
        hasProject: !!project,
        title: project?.name || "I-Simpa",
      });
    }
    return () => window.removeEventListener("isimpa-desktop-action", handler);
  });
  const activity = jobs.find((j) => !terminal(j.state)),
    activityText = preparingRun
      ? "Preparing"
      : activity
        ? activity.progress == null
          ? "Running"
          : (Math.floor(activity.progress * 1000) / 10).toFixed(1) + "%"
        : String(jobs.length || "");
  const saveState =
    project?.storageState === "session_only"
      ? "Session only"
      : project?.dirty
        ? "Modified"
        : "Saved";
  return (
    <div
      className={"native-workbench workbench workspace-" + workspace}
      data-native-menus={nativeMenusReady ? "ready" : "fallback"}
    >
      <nav
        className="workspace-bar compact-workspace-bar"
        aria-label="Workspaces"
      >
        {!nativeMenusReady && (
          <ApplicationMenuButton
            menus={applicationMenus}
            onMenu={(name, r) => {
              menuOwner.current = document;
              setActivePanelDocument(document);
              setMenuPosition({ x: r.left, y: r.bottom + 4 });
              setMenu(name);
            }}
          />
        )}
        <div className="workspace-tabs">
          {[
            ["model", "Model", "box"],
            ["calculate", "Calculate", "play"],
            ["results", "Results", "chart"],
          ].map(([id, label, icon]) => (
            <button
              key={id}
              data-native-workspace={id}
              className={workspace === id ? "active" : ""}
              aria-current={workspace === id ? "page" : undefined}
              onClick={() => {
                if (id !== workspace && !draftGuard()) return;
                setWorkspace(id);
                setMenu("");
              }}
            >
              <Icon name={icon as any} />
              {t(label)}
            </button>
          ))}
        </div>
        <div className="document-title">
          {!nativeMenusReady && (
            <strong className="native-title" title={project?.name || "I-Simpa"}>
              {project?.name || "I-Simpa"}
            </strong>
          )}
          {project && (
            <>
              <select
                className="editing-scenario-select"
                aria-label="Editing scenario"
                title={
                  "Editing scenario: " +
                  (project.study?.scenarios.find(
                    (s) => s.id === project.context.scenarioId,
                  )?.name || "Baseline")
                }
                value={project.context.scenarioId}
                disabled={busy}
                onChange={(e) =>
                  void act(() => activateScenario(e.target.value))
                }
              >
                {project.study?.scenarios.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                )) || (
                  <option value={project.context.scenarioId}>Baseline</option>
                )}
              </select>
              <span
                className="project-storage-status"
                role="status"
                aria-label={saveState}
                title={saveState}
              >
                <Icon name={project.dirty ? "warning" : "check"} size={12} />
                <span>{saveState}</span>
              </span>
            </>
          )}
        </div>
        {workspace === "results" && (
          <div
            className="workspace-context"
            title="Viewing captured calculation inputs"
          >
            <Icon name="lock" size={12} />
            {resultMode === "single"
              ? "Run " +
                (jobs.findIndex(
                  (j) =>
                    j.jobId ===
                    (jobId || jobs.filter(jobHasResults).at(-1)?.jobId),
                ) +
                  1)
              : "Comparison"}
          </div>
        )}
        <Button
          className="workbench-activity"
          icon="play"
          aria-label="Calculations"
          title={
            activity
              ? "Active calculation: " + activityText
              : jobs.length +
                " calculations · " +
                (jobs.length ? jobStatusLabel(jobs.at(-1)!) : "No runs yet")
          }
          onClick={openActivity}
        >
          <span className="activity-label">Calculations</span>
          {activityText && (
            <span className="activity-count">{activityText}</span>
          )}
        </Button>
        {(preparingRun || progressJob) && (
          <progress
            className="workbench-activity-progress"
            aria-label="Active calculation progress"
            max={1}
            value={
              !preparingRun && progressJob?.progress != null
                ? progressJob.progress
                : undefined
            }
          />
        )}
        <input
          ref={upload}
          type="file"
          accept=".isimpa,.proj"
          hidden
          aria-label="Open native project file"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) void openFile(f);
            e.target.value = "";
          }}
        />
      </nav>
      {workspace === "model" && project && (
        <div className="command-ribbon">
          <ModelRibbon
            filter={selectionFilter}
            onFilter={(filter) => {
              setSelectionFilter(filter);
              setDisplay((d) => ({ ...d, filter }));
            }}
            tool={display.tool}
            canUndo={!busy && project.canUndo}
            canRedo={!busy && project.canRedo}
            onMenu={openNativeMenu}
            disabled={{
              move:
                !editablePosition || busy
                  ? "Select a source or point receiver to edit its position."
                  : undefined,
              rotate: !project.selection.length
                ? "Select objects to rotate."
                : undefined,
              copy: canCopy
                ? undefined
                : "Select sources or receivers to copy.",
              measure: undefined,
            }}
            onCommand={(id) => {
              if (id === "rotate") openSpecialist("transform");
              else if (id === "undo") nativeUndo();
              else if (id === "redo") nativeUndo(true);
              else if (id === "move") moveSelection();
              else if (id === "measure") {
                setMeasurePoints([]);
                setMessage("Measure: Shift + Alt-click two model points.");
              } else if (id === "select")
                setDisplay((d) => ({ ...d, tool: "select" }));
              else if (bindings[id]) bindings[id]!();
              else showProperties();
            }}
          />
        </div>
      )}
      {workspace === "calculate" && project && (
        <div className="command-ribbon">
          <CalculationRibbon
            methodLabel={
              calculateMode === "early"
                ? "first reflections"
                : calculateMode === "direct"
                  ? "coherent direct"
                  : "SPPS"
            }
            panelsVisible={calculateMode === "spps"}
            onModel={() => setWorkspace("model")}
            onReview={() => {
              if (calculateMode !== "spps") {
                document
                  .querySelector(".native-direct-setup")
                  ?.scrollIntoView({ block: "start" });
                return;
              }
              setCalculationFocus("review");
              document
                .getElementById("calculate-review")
                ?.scrollIntoView({ block: "start" });
            }}
            onRun={
              calculateMode !== "spps"
                ? () =>
                    document
                      .querySelector<HTMLButtonElement>("[data-direct-run]")
                      ?.click()
                : () => void act(run)
            }
            blocked={
              calculateMode !== "spps"
                ? busy || !scope.sourceIds.length
                : runBlocked
            }
            preparing={preparingRun}
            queue={!!progressJob}
            referenceOpen={panels.layout["calculation-project"].open}
            onReference={() =>
              panels.set("calculation-project", {
                open: !panels.layout["calculation-project"].open,
              })
            }
            detailsOpen={panels.layout.calculation.open}
            onDetails={() =>
              panels.set("calculation", {
                open: !panels.layout.calculation.open,
              })
            }
          />
        </div>
      )}

      {error && (
        <div className="native-error" role="alert">
          {error}
          <button onClick={() => setError("")}>{t("Dismiss")}</button>
        </div>
      )}
      {message && (
        <div className="native-message" role="status">
          {message}
          <button
            aria-label="Dismiss notification"
            onClick={() => setMessage("")}
          >
            ×
          </button>
        </div>
      )}
      {!project ? (
        <main className="native-start">
          <h1>{t("I-Simpa")}</h1>
          <div className="native-actions">
            <Button
              icon="plus"
              className="primary"
              disabled={!connected || busy}
              onClick={() => setLifecycle("new")}
            >
              {t("New project")}
            </Button>
            <Button
              icon="open"
              disabled={!connected || busy}
              onClick={() =>
                desktop() ? void desktopOpen() : upload.current?.click()
              }
            >
              {t("Open project…")}
            </Button>
            <Button
              disabled={!connected || busy}
              onClick={() => setLifecycle("recent")}
            >
              {t("Recent projects")}
            </Button>
            <Button
              disabled={!connected || busy}
              onClick={() => setLifecycle("recovery")}
            >
              {t("Recovery")}
            </Button>
          </div>
          {examples.length > 0 && (
            <>
              <h2>{t("Reference projects")}</h2>
              {examples.map((e) => (
                <article key={e.assetId}>
                  <strong>{e.name}</strong>
                  <Button
                    disabled={busy}
                    onClick={() => void act(() => open(e.assetId))}
                  >
                    {t("Open project")}
                  </Button>
                  <a href={e.url} target="_blank" rel="noreferrer">
                    {t("Source")}
                  </a>
                </article>
              ))}
            </>
          )}
        </main>
      ) : (
        <>
          <main
            className="native-layout"
            data-details-side={nativeDockLayout.side || "right"}
            style={{
              display: workspace === "model" ? "grid" : "none",
              gridTemplateColumns:
                (panels.layout.project.open &&
                panels.layout.project.mode === "docked"
                  ? "260px "
                  : "") +
                (nativeDockLayout.open &&
                nativeDockLayout.mode === "docked" &&
                nativeDockLayout.side === "left"
                  ? "360px "
                  : "") +
                "minmax(0,1fr)" +
                (nativeDockLayout.open &&
                nativeDockLayout.mode === "docked" &&
                nativeDockLayout.side !== "left"
                  ? " 360px"
                  : ""),
            }}
          >
            <DockablePanel
              id="project"
              title="Project structure"
              className="native-tree-dock"
            >
              <aside className="native-tree baseline-native-tree">
                <NativeProjectTree
                  colorBy={display.colorBy}
                  onGroup={(ids, path) => {
                    if (draftGuard())
                      void act(async () =>
                        accept(
                          await client.command<ProjectSnapshot>(
                            "workspace.apply",
                            {
                              action: "bulk-properties",
                              ids,
                              text: JSON.stringify({ group: path }),
                            },
                            project.context,
                          ),
                        ),
                      );
                  }}
                  onSourceMenu={(e) => openNativeMenu("Sources", e)}
                  onCreateRoom={() => beginLifecycle("room")}
                  onCreateFitting={() => openSpecialist("fitting-zone")}
                  project={project}
                  busy={busy}
                  onCreate={(kind) => beginActor(kind)}
                  hiddenIds={display.hiddenIds}
                  onVisibility={(ids, visible) =>
                    setDisplay((d) => ({
                      ...d,
                      hiddenIds: visible
                        ? d.hiddenIds.filter((id) => !ids.includes(id))
                        : [...new Set([...d.hiddenIds, ...ids])],
                    }))
                  }
                  onSelect={pickMany}
                  onUnavailable={setMessage}
                />
              </aside>
            </DockablePanel>
            <div className="native-model-centre">
              {!project.geometry && (
                <div className="native-empty-actions">
                  <Button
                    icon="open"
                    onClick={() => openSpecialist("geometry-import")}
                  >
                    {t("Import room geometry")}
                  </Button>
                  <Button icon="box" onClick={() => beginLifecycle("room")}>
                    {t("Create rectangular room")}
                  </Button>
                </div>
              )}
              <DockablePanel
                id="viewport"
                title="3D model"
                className="native-viewport-dock"
              >
                <NativeViewportToolbar
                  scene={scene}
                  display={display}
                  onDisplay={(p) => setDisplay((d) => ({ ...d, ...p }))}
                  split={splitView}
                  onSplit={() => setSplitView((v) => !v)}
                  onMenu={(e) => openNativeMenu("Display", e)}
                  original={!!project.geometry?.appearanceHash}
                />
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: splitView ? "1fr 1fr" : "1fr",
                    flex: "1 1 auto",
                    minHeight: 0,
                  }}
                >
                  <NativeScene
                    diagnosticEdges={modelIssueEdges}
                    client={client}
                    project={project}
                    onPick={pick}
                    onFrame={pickMany}
                    onMeasure={(point) =>
                      setMeasurePoints((old) => {
                        const ps = [...old, point].slice(-2);
                        if (ps.length === 2)
                          setMessage(
                            "Distance: " +
                              Math.hypot(
                                ...ps[0].map((v, i) => ps[1][i] - v),
                              ).toFixed(4) +
                              " m",
                          );
                        return ps;
                      })
                    }
                    onReady={setScene}
                    onFitReady={(fn) => {
                      fitNativeSelection.current = fn;
                    }}
                    placement={placement}
                    onContext={(x, y, ids) => {
                      contextOwner.current =
                        scene?.renderer.domElement.ownerDocument || document;
                      setActivePanelDocument(contextOwner.current);
                      const retained = project.selection.some((s) =>
                        ids.includes(s.entityId),
                      );
                      if (!retained && ids[0]) pick(ids[0], "replace");
                      setContextMenu({ x, y, ids });
                    }}
                    display={display}
                  />
                  {splitView && (
                    <NativeScene
                      client={client}
                      project={project}
                      onPick={pick}
                      onFrame={pickMany}
                      display={display}
                      onReady={(s) => s.view("front")}
                    />
                  )}
                </div>
              </DockablePanel>
              <DockablePanel
                id="worksheet"
                title="Edit selection"
                className="native-worksheet-dock"
              >
                <NativeWorksheet
                  project={project}
                  busy={busy}
                  onEdit={(id, key, value) =>
                    void act(async () =>
                      accept(
                        await client.command<ProjectSnapshot>(
                          "entity.update",
                          {
                            entity: project.entities.find(
                              (e) => e.ref.entityId === id,
                            )!.ref,
                            changes: [{ key, value }],
                          },
                          project.context,
                        ),
                      ),
                    )
                  }
                />
              </DockablePanel>
            </div>
            <div
              className="native-properties-dock native-side-slot"
              ref={setSideTarget}
            />
          </main>
          {workspace === "calculate" ? (
            <div
              className={
                calculateMode !== "spps"
                  ? "native-direct-workspace"
                  : "native-energy-workspace"
              }
            >
              <div className="native-actions" style={{ padding: "8px 18px" }}>
                <label className="field">
                  Calculation method
                  <select
                    aria-label="Calculation method"
                    value={calculateMode}
                    onChange={(e) => {
                      if (draftGuard()) setCalculateMode(e.target.value);
                    }}
                  >
                    <option value="spps">SPPS · energy tracing</option>
                    <option value="direct">
                      Coherent direct · point sources
                    </option>
                    <option value="early">Direct + first reflections</option>
                  </select>
                </label>
              </div>
              {calculateMode !== "spps" && (
                <NativeDirectCalculate
                  early={calculateMode === "early"}
                  job={progressJob}
                  onActivity={openActivity}
                  scope={scope}
                  client={client}
                  project={project}
                  onProject={accept}
                  onProcessing={() => setProcessingOpen(true)}
                  onJob={(next) => {
                    setJobs((old) => [...old, next]);
                    setJob(next.jobId);
                    setMessage(
                      calculateMode === "early"
                        ? "First-order reflection run captured."
                        : "Coherent direct run captured.",
                    );
                  }}
                />
              )}
              <NativeCalculate
                scopeOnly={calculateMode !== "spps"}
                scope={scope}
                onScope={setScope}
                scopeLoading={scopeLoading}
                job={progressJob}
                preparing={preparingRun}
                queued={activeJobs.filter((j) => j.state === "queued").length}
                onActivity={openActivity}
                project={project}
                cap={cap}
                bands={bands}
                onBands={setBands}
                settings={settings}
                onSettings={setSettings}
                outputs={outputIds}
                onOutputs={setOutputIds}
                busy={busy}
                focus={calculationFocus}
                onFocus={setCalculationFocus}
                onModel={() => setWorkspace("model")}
                onApply={() => {
                  if (!draftGuard(true)) return;
                  void act(async () => {
                    await accept(await configure());
                    setMessage("Calculation settings saved to the project.");
                  });
                }}
                onRun={() => void act(run)}
              />
            </div>
          ) : null}
          {(workspace === "results" || resultsVisited) && (
            <div
              className="native-results-host"
              style={{ display: workspace === "results" ? "flex" : "none" }}
            >
              <NativeResults
                key={project.context.documentId}
                client={client}
                project={project}
                jobs={jobs.filter(
                  (j) =>
                    !project.study?.runVisibility?.some(
                      (r) => r.jobId === j.jobId && r.state !== "visible",
                    ),
                )}
                initialJobId={jobId}
                onJobChange={setJob}
                onError={setError}
                onProjectChange={updateStudy}
                onModeChange={setResultMode}
                onCatalog={() => setSpecialist("result-catalog")}
              />
            </div>
          )}
        </>
      )}
      {project && (
        <DockablePanel
          id="native-properties"
          title={
            actor?.kind === "source" || entity?.ref.kind === "source"
              ? "Source editor"
              : actor?.kind === "point_receiver"
                ? "Receiver editor"
                : actor?.kind === "surface_receiver"
                  ? "Mapping surface"
                  : "Properties"
          }
          className="native-properties-dock"
          dockTarget={sideTarget}
          panelChoices={sideChoices}
          activeWhenDocked={workspace === "model"}
        >
          <aside className="native-properties">
            {!actor && project.selection.length > 1 && (
              <NativeBulkProperties
                entities={project.selection
                  .map(
                    (ref) =>
                      project.entities.find(
                        (e) => e.ref.entityId === ref.entityId,
                      )!,
                  )
                  .filter(Boolean)}
                busy={busy}
                onApply={(changes) =>
                  void act(async () =>
                    accept(
                      await client.command<ProjectSnapshot>(
                        "workspace.apply",
                        {
                          action: "bulk-properties",
                          ids: project.selection.map((r) => r.entityId),
                          text: JSON.stringify(changes),
                        },
                        project.context,
                      ),
                    ),
                  )
                }
              />
            )}{" "}
            {(entity?.ref.kind === "source" || actor?.kind === "source") && (
              <>
                <div className="native-actions">
                  <Button
                    icon="plus"
                    disabled={busy}
                    onClick={() => beginActor("source")}
                  >
                    {t("New")}
                  </Button>
                  <Button
                    disabled={busy}
                    onClick={() => beginActor("source", true)}
                  >
                    {t("Line")}
                  </Button>
                  <Button
                    icon="open"
                    disabled={busy}
                    onClick={() => beginActor("source", false, "import")}
                  >
                    {t("Import")}
                  </Button>
                  {entity?.ref.kind === "source" && !actor && (
                    <Button
                      disabled={busy}
                      onClick={() => setProcessingOpen(true)}
                    >
                      Processing
                    </Button>
                  )}
                </div>
                <label className="field">
                  {t("Source")}
                  <select
                    aria-label="Native source"
                    value={
                      actor?.kind === "source"
                        ? ""
                        : entity?.ref.kind === "source"
                          ? entity.ref.entityId
                          : ""
                    }
                    onChange={(e) => {
                      if (e.target.value) pick(e.target.value, "replace");
                    }}
                  >
                    {actor?.kind === "source" && (
                      <option value="">Unsaved new source</option>
                    )}
                    {source.map((s) => (
                      <option key={s.ref.entityId} value={s.ref.entityId}>
                        {s.label}
                      </option>
                    ))}
                  </select>
                </label>
              </>
            )}
            {actor ? (
              <NativeActorDraft
                key={actor.serial}
                request={actor}
                project={project}
                client={client}
                busy={busy}
                onClose={() => {
                  setActor(null);
                  setPlacement(undefined);
                }}
                onPlace={(z, onPick) => {
                  setPlacement({
                    z,
                    onPick: (p) => {
                      onPick(p);
                      setPlacement(undefined);
                      setMessage(
                        "Position placed. Create the object to apply it.",
                      );
                    },
                  });
                  setMessage(
                    "Click the model at Z = " + z + " m to place the draft.",
                  );
                }}
                onCreate={(kind, objects) =>
                  perform(async () => {
                    await accept(
                      await client.command<ProjectSnapshot>(
                        "entity.create",
                        { kind, objects },
                        project.context,
                      ),
                    );
                  })
                }
                onImported={(p) => perform(async () => accept(p))}
              />
            ) : selected.length > 0 &&
              selected.length === project.selection.length ? (
              <>
                {selected.length === 1 && (
                  <NativeInputEditor
                    entity={selected[0]}
                    busy={busy}
                    onClone={() => {}}
                    onApply={(changes) =>
                      void act(async () =>
                        accept(
                          await client.command<ProjectSnapshot>(
                            "entity.update",
                            { entity: selected[0].ref, changes },
                            project.context,
                          ),
                        ),
                      )
                    }
                  />
                )}
                <span className="pill">
                  <Icon name="lock" size={12} />
                  {selected.every((e) =>
                    e.properties.some(
                      (p) =>
                        p.spec.key === "geometry.editable" && p.value === true,
                    ),
                  )
                    ? "Geometry editing enabled"
                    : "Geometry protected"}
                </span>
                <Button
                  disabled={busy}
                  onClick={() => openSpecialist("geometry-protection")}
                >
                  {t("Surface protection\u2026")}
                </Button>
                <label className="field">
                  {t("Assigned material")}
                  <select
                    aria-label="Native assigned material"
                    value={material}
                    onChange={(e) => setMaterial(e.target.value)}
                  >
                    <option value="">
                      {t(
                        selected.length > 1 &&
                          new Set(
                            selected.map(
                              (e) =>
                                e.properties.find((p) => p.spec.key === "idmat")
                                  ?.value,
                            ),
                          ).size > 1
                          ? "Mixed materials"
                          : "Choose…",
                      )}
                    </option>
                    {materials.map((e) => (
                      <option key={e.ref.entityId} value={e.ref.entityId}>
                        {e.label}
                      </option>
                    ))}
                  </select>
                </label>
                <div className="native-actions">
                  <button
                    className="button primary"
                    disabled={busy || !material}
                    onClick={() => {
                      if (!draftGuard()) return;
                      void act(async () => {
                        await accept(
                          await client.command<ProjectSnapshot>(
                            "material.assign",
                            {
                              surfaces: selected.map((e) => e.ref),
                              material: materials.find(
                                (e) => e.ref.entityId === material,
                              )!.ref,
                              side: "front",
                            },
                            project.context,
                          ),
                        );
                        setMessage(
                          "Native material assignment applied. Existing runs retain their captured inputs.",
                        );
                      });
                    }}
                  >
                    {t("Assign to selection")}
                  </button>
                  <button
                    disabled={busy || !material}
                    onClick={() => panels.show("materials")}
                  >
                    {t("Materials\u2026")}
                  </button>
                </div>
              </>
            ) : entity ? (
              <NativeInputEditor
                onSurfaceState={() => openSpecialist("geometry-protection")}
                onBinding={() => openSpecialist("scene-binding")}
                entity={entity}
                busy={busy}
                onPolygon={
                  entity.mappingPolygonM
                    ? () => openSpecialist("mapping-properties")
                    : undefined
                }
                onBalloon={
                  entity.ref.kind === "source"
                    ? () => {
                        if (draftGuard()) {
                          setBalloonTarget(entity.ref.entityId);
                          setLifecycle("balloon");
                        }
                      }
                    : undefined
                }
                onApply={(changes) =>
                  void act(async () => {
                    await accept(
                      await client.command<ProjectSnapshot>(
                        "entity.update",
                        { entity: entity.ref, changes },
                        project.context,
                      ),
                    );
                    setMessage(
                      "Acoustic inputs applied. Existing runs retain their captured inputs.",
                    );
                  })
                }
                onClone={(name) =>
                  void act(async () => {
                    await accept(
                      await client.command<ProjectSnapshot>(
                        "material.clone",
                        { material: entity.ref, name },
                        project.context,
                      ),
                    );
                    setMessage(
                      "Project material copy created. Edit its coefficients, then assign it to surfaces.",
                    );
                  })
                }
              />
            ) : project.selection.length ? (
              <section aria-label="Multiple selection">
                <p>
                  {t(
                    "Use Edit selection to edit the selected objects together.",
                  )}
                </p>
                <Button onClick={() => panels.show("worksheet")}>
                  {t("Edit selection")}
                </Button>
              </section>
            ) : (
              <NativeProjectOverview
                client={client}
                project={project}
                busy={busy}
                onRename={(id, name) =>
                  perform(async () => {
                    if (!draftGuard())
                      throw Error("Apply or discard your draft first.");
                    await accept(
                      await client.command<ProjectSnapshot>(
                        "workspace.apply",
                        { action: "rename-space", ids: [id], name },
                        project.context,
                      ),
                    );
                  })
                }
                onBoundary={(ids) => pickMany(ids, "replace")}
                onRoom={() => openSpecialist("room")}
                onScenarios={() => bindings.scenarios?.()}
              />
            )}
            <details>
              <summary>{t("Preparation")}</summary>
              {project.warnings.map((w, i) => (
                <p key={i} className="micro">
                  {w}
                </p>
              ))}
            </details>
          </aside>
        </DockablePanel>
      )}
      {project && (
        <DockablePanel
          id="room"
          title="Room Properties"
          busy={roomBusy}
          className="native-properties-dock"
          dockTarget={sideTarget}
          panelChoices={sideChoices}
          activeWhenDocked={workspace === "model"}
        >
          <NativeRoomProperties
            onBusyChange={setRoomBusy}
            client={client}
            project={project}
            busy={busy}
            onProject={async (p) => {
              await accept(p);
            }}
            onBoundary={(ids) => {
              if (!draftGuard()) return;
              setWorkspace("model");
              pickMany(ids, "replace");
              setTimeout(() => fitNativeSelection.current?.(ids), 80);
            }}
            onScenarios={() => bindings.scenarios?.()}
          />
        </DockablePanel>
      )}
      {project && (
        <DockablePanel
          id="materials"
          title="Materials"
          busy={busy}
          className="native-materials-host"
          dockTarget={sideTarget}
          panelChoices={sideChoices}
          activeWhenDocked={workspace === "model"}
        >
          <NativeMaterialBrowser
            project={project}
            busy={busy}
            onEdit={(id, changes) =>
              void act(async () =>
                accept(
                  await client.command<ProjectSnapshot>(
                    "entity.update",
                    {
                      entity: project.entities.find(
                        (e) => e.ref.entityId === id,
                      )!.ref,
                      changes,
                    },
                    project.context,
                  ),
                ),
              )
            }
            onClone={(id, name) =>
              void act(async () =>
                accept(
                  await client.command<ProjectSnapshot>(
                    "material.clone",
                    {
                      material: project.entities.find(
                        (e) => e.ref.entityId === id,
                      )!.ref,
                      name,
                    },
                    project.context,
                  ),
                ),
              )
            }
            onAssign={(id) =>
              void act(async () =>
                accept(
                  await client.command<ProjectSnapshot>(
                    "material.assign",
                    {
                      surfaces: selected.map((e) => e.ref),
                      material: project.entities.find(
                        (e) => e.ref.entityId === id,
                      )!.ref,
                      side: "front",
                    },
                    project.context,
                  ),
                ),
              )
            }
          />
        </DockablePanel>
      )}

      {activityOpen && (
        <DockablePanel
          id="job"
          title="Calculations"
          className="native-activity-host"
        >
          <NativeActivity
            client={client}
            project={project}
            jobs={jobs}
            preparing={preparingRun}
            busy={busy}
            onError={setError}
            onClose={() => {
              setActivityOpen(false);
              panels.set("job", { open: false });
            }}
            onInspect={(id) => {
              setJob(id);
              setWorkspace("results");
              setActivityOpen(false);
              panels.set("job", { open: false });
            }}
            onCancel={(id) =>
              void act(async () => {
                const next = await client.command<Job>("job.cancel", {
                  jobId: id,
                });
                setJobs((old) => old.map((j) => (j.jobId === id ? next : j)));
              })
            }
            onRetry={(job, mode) =>
              void act(async () => {
                if (!project || !draftGuard(true)) return;
                if (
                  mode === "current" &&
                  job.capture.effectiveMethods[0]?.methodId !== "ctr"
                ) {
                  await run(job);
                  return;
                }
                setPreparingRun(true);
                try {
                  const next = await client.command<Job>(
                    "job.retry",
                    mode === "captured"
                      ? { jobId: job.jobId, mode }
                      : {
                          jobId: job.jobId,
                          mode,
                          request: {
                            ...job.capture.request,
                            requestId: crypto.randomUUID(),
                            context: project.context,
                          },
                        },
                    project.context,
                  );
                  setJobs((old) => [...old, next]);
                  setProject((old) =>
                    old &&
                    old.context.projectId === next.capture.context.projectId
                      ? { ...old, dirty: true }
                      : old,
                  );
                  setJob(next.jobId);
                } finally {
                  setPreparingRun(false);
                }
              })
            }
            onVisibility={(id, mode) =>
              void act(async () => {
                if (project && draftGuard()) {
                  await accept(
                    await client.command<ProjectSnapshot>(
                      "workspace.apply",
                      { action: "run-visibility", ids: [id], format: mode },
                      project.context,
                    ),
                  );
                  if (mode !== "visible") setJob("");
                }
              })
            }
          />
        </DockablePanel>
      )}

      {menu &&
        createPortal(
          <ContextMenu
            className="context-menu native-baseline-menu"
            role="menu"
            style={{
              position: "fixed",
              zIndex: 130,
              left: Math.max(
                8,
                Math.min(
                  menuPosition.x,
                  (menuOwner.current.defaultView?.innerWidth || innerWidth) -
                    280,
                ),
              ),
              top: Math.max(
                8,
                Math.min(
                  menuPosition.y,
                  (menuOwner.current.defaultView?.innerHeight || innerHeight) -
                    400,
                ),
              ),
              maxHeight: "calc(100vh - 100px)",
              overflowY: "auto",
            }}
            onClose={() => setMenu("")}
          >
            <div className="context-menu-title">{menu}</div>
            {menu === "Display" && (
              <div className="viewport-display-options">
                <label>
                  Color by
                  <select
                    aria-label="Display color by"
                    value={display.colorBy}
                    onChange={(e) =>
                      setDisplay((d) => ({
                        ...d,
                        colorBy: e.target
                          .value as NativeDisplayOptions["colorBy"],
                      }))
                    }
                  >
                    <option value="material">Material</option>
                    <option value="group">Group</option>
                    {project?.geometry?.appearanceHash && (
                      <option value="original">Original CAD</option>
                    )}
                  </select>
                </label>
                <label>
                  Style
                  <select
                    aria-label="Display visual style"
                    value={display.style}
                    onChange={(e) =>
                      setDisplay((d) => ({
                        ...d,
                        style: e.target.value as NativeDisplayOptions["style"],
                      }))
                    }
                  >
                    <option value="xray">X-ray</option>
                    <option value="solid">Shaded</option>
                    <option value="wire">Wireframe</option>
                  </select>
                </label>
              </div>
            )}
            {menuItems.map(([id, label, icon]) => (
              <button
                key={id}
                role="menuitem"
                data-command={id}
                disabled={
                  busy ||
                  !bindings[id] ||
                  applicationMenus
                    .find((m) => m.id === menu)
                    ?.items.find((c) => c.id === id)?.enabled === false
                }
                title={
                  !bindings[id] || (menu === "Create" && workspace !== "model")
                    ? applicationMenus
                        .find((m) => m.id === menu)
                        ?.items.find((c) => c.id === id)?.reason ||
                      disabledMenuReason(id)
                    : id === "save" || id === "save-as"
                      ? "Save a separate native copy; the original file stays unchanged."
                      : undefined
                }
                onClick={() => {
                  setMenu("");
                  bindings[id]?.();
                }}
              >
                <Icon name={icon as any} />
                {t(label)}
              </button>
            ))}
          </ContextMenu>,
          menuOwner.current.body,
        )}

      {contextMenu &&
        createPortal(
          <ContextMenu
            className="context-menu native-context-menu"
            style={{
              position: "fixed",
              zIndex: 120,
              left: Math.min(
                contextMenu.x,
                (contextOwner.current.defaultView?.innerWidth || innerWidth) -
                  260,
              ),
              top: Math.min(
                contextMenu.y,
                (contextOwner.current.defaultView?.innerHeight || innerHeight) -
                  380,
              ),
            }}
            onClose={() => setContextMenu(null)}
          >
            <div className="context-menu-title">
              {project?.selection.length ? "Selected objects" : "Model tools"}
            </div>
            <button
              role="menuitem"
              disabled={!project?.selection.length || busy}
              onClick={() => viewCommand("properties")}
            >
              <Icon name="properties" />
              {t("Properties")}
            </button>
            <button role="menuitem" onClick={() => viewCommand("materials")}>
              <Icon name="layers" />
              {t("Materials\u2026")}
            </button>
            <button role="menuitem" onClick={() => viewCommand("zoom extents")}>
              <Icon name="fit" />
              {t("Zoom Extents")}
            </button>
            <button
              role="menuitem"
              disabled={!project?.selection.length}
              onClick={() => {
                setDisplay((d) => ({
                  ...d,
                  hiddenIds: [
                    ...new Set([
                      ...d.hiddenIds,
                      ...(project?.selection.map((s) => s.entityId) || []),
                    ]),
                  ],
                }));
                setContextMenu(null);
              }}
            >
              <Icon name="hidden" />
              {t("Hide selection")}
            </button>
            <button role="menuitem" onClick={() => viewCommand("show all")}>
              <Icon name="eye" />
              {t("Show all objects")}
            </button>
            <button
              role="menuitem"
              disabled={!editablePosition || busy}
              onClick={() => viewCommand("move")}
            >
              <Icon name="move" />
              {t("Move")}
            </button>
            <button
              role="menuitem"
              disabled={!project?.selection.length || busy}
              onClick={() => {
                setContextMenu(null);
                openSpecialist("transform");
              }}
            >
              {t("Rotate\u2026")}
            </button>
            {[
              ["copy", "Copy"],
              ["delete", "Delete"],
            ].map(([id, label]) => (
              <button
                key={id}
                role="menuitem"
                data-native-context-command={id}
                disabled={busy || project?.readOnly || !bindings[id]}
                title={
                  !bindings[id]
                    ? "Select sources or receivers. Surface geometry stays protected."
                    : undefined
                }
                onClick={() => {
                  setContextMenu(null);
                  bindings[id]?.();
                }}
              >
                {t(label)}
              </button>
            ))}
            {contextMenu.ids.length > 1 && (
              <>
                <div className="context-menu-title">{t("Select behind")}</div>
                {contextMenu.ids.map((id) => (
                  <button
                    key={id}
                    onClick={() => {
                      pick(id, "replace");
                      setContextMenu(null);
                    }}
                  >
                    {project?.entities.find((e) => e.ref.entityId === id)
                      ?.label || id}
                  </button>
                ))}
              </>
            )}
          </ContextMenu>,
          contextOwner.current.body,
        )}

      {modelChecks && project && (
        <NativeModelChecks
          onProject={accept}
          locked={busy}
          onHighlight={setModelIssueEdges}
          client={client}
          project={project}
          onSelect={async (ids) => {
            const selected = await pickMany(ids, "replace");
            if (selected) setTimeout(() => fitNativeSelection.current?.(ids), 80);
            return selected;
          }}
          onClose={() => setModelChecks(false)}
        />
      )}
      {exampleManager && (
        <NativeExamples
          examples={examples}
          busy={busy}
          onClose={() => setExampleManager(false)}
          onGuide={() => {
            setExampleManager(false);
            setAcceptance(true);
          }}
          onOpen={(id) =>
            void canLeave().then((ok) => {
              if (ok)
                void act(async () => {
                  await open(id);
                  setExampleManager(false);
                });
            })
          }
        />
      )}
      {acceptance && (
        <NativeHumanAcceptance
          client={client}
          project={project}
          onClose={() => setAcceptance(false)}
        />
      )}
      {referenceHelp && (
        <NativeReferenceHelp
          mode={referenceHelp}
          client={client}
          onClose={() => setReferenceHelp(null)}
        />
      )}
      {processingOpen && project && (
        <NativeSourceProcessing
          client={client}
          project={project}
          onProject={accept}
          onClose={() => setProcessingOpen(false)}
        />
      )}
      {specialist && project && (
        <NativeWorkspaceTools
          onBusyChange={setSpecialistBusy}
          key={specialist}
          tool={specialist}
          scene={scene}
          display={display}
          onDisplay={(patch) =>
            setDisplay((old) => {
              const next = { ...old, ...patch };
              saveNativeView(next);
              return next;
            })
          }
          client={client}
          project={project}
          onClose={() => setSpecialist(null)}
          onSelect={(ids) => pickMany(ids, "replace")}
          onProject={async (p) => {
            await accept(p);
            const state = await (await client.request("/api/v1/state")).json();
            setJobs(state.jobs);
          }}
        />
      )}
      {cadImport && project && (
        <NativeCadImport
          client={client}
          project={project}
          onClose={() => setCadImport(false)}
          onImported={async (p) => {
            await accept(p);
            setCadImport(false);
            setMessage(
              "CAD groups and receiving areas imported. Save a native copy to retain them.",
            );
          }}
        />
      )}
      {scenarioManager && project && (
        <NativeScenarios
          project={project}
          busy={busy}
          onClose={() => setScenarioManager(false)}
          onActivate={(id) => perform(() => activateScenario(id))}
          onDuplicate={(name) =>
            perform(async () =>
              loadSnapshot(
                await client.command<ProjectSnapshot>(
                  "scenario.duplicate",
                  { name },
                  project.context,
                ),
              ),
            )
          }
          onRename={(scenarioId, name) =>
            perform(async () =>
              updateStudy(
                await client.command<ProjectSnapshot>(
                  "scenario.rename",
                  { scenarioId, name },
                  project.context,
                ),
              ),
            )
          }
        />
      )}
      {lifecycle === "new" && (
        <NativeNewProject
          busy={busy}
          onClose={() => setLifecycle(null)}
          onCreate={(name, geometry, dimensionsM) =>
            perform(async () => {
              await loadSnapshot(
                await client.command<ProjectSnapshot>("project.new", {
                  name,
                  geometry,
                  ...(geometry === "box" ? { dimensionsM } : {}),
                }),
              );
              setMessage(
                "New study ready. Save as .isimpa to keep a portable copy.",
              );
            })
          }
        />
      )}
      {lifecycle === "room" && project && (
        <NativeNewProject
          roomOnly
          busy={busy}
          onClose={() => setLifecycle(null)}
          onCreate={(_name, _geometry, dimensionsM) =>
            perform(async () => {
              await accept(
                await client.command<ProjectSnapshot>(
                  "geometry.box",
                  { dimensionsM },
                  project.context,
                ),
              );
            })
          }
        />
      )}
      {lifecycle === "geometry" && project && (
        <NativeGeometryIntake
          project={project}
          client={client}
          busy={busy}
          onClose={() => setLifecycle(null)}
          onImport={(assetId, units, sourceSha256) =>
            perform(async () => {
              await accept(
                await client.command<ProjectSnapshot>(
                  "geometry.import",
                  { assetId, units, sourceSha256 },
                  project.context,
                ),
              );
              setMessage(
                "Room geometry and receiving areas imported. Assign the intended materials before calculating.",
              );
            })
          }
        />
      )}
      {(lifecycle === "saveas" || lifecycle === "legacy") && project && (
        <NativeSaveAs
          project={project}
          client={client}
          legacy={lifecycle === "legacy"}
          busy={busy}
          onClose={() => setLifecycle(null)}
          onSave={(name, format) =>
            perform(async () => {
              const p = await configure();
              const saved = await client.command<SavedCopy>(
                "project.save_copy",
                { destinationToken: "study-" + Date.now(), format, name },
                p.context,
              );
              await client.download(saved.asset);
              setProject({ ...p, dirty: saved.dirty });
              setMessage("Saved " + saved.asset.name);
            })
          }
        />
      )}
      {(lifecycle === "recent" || lifecycle === "recovery") && (
        <NativeProjectManager
          client={client}
          busy={busy}
          recovery={lifecycle === "recovery"}
          onClose={() => setLifecycle(null)}
          onOpen={async (id) => {
            if (!(await canLeave())) throw Error("Project switch cancelled");
            await perform(() => open(id));
          }}
          onActivate={async (documentId) => {
            if (!(await canLeave())) throw Error("Project switch cancelled");
            await perform(async () =>
              loadSnapshot(
                await client.command<ProjectSnapshot>("project.activate", {
                  documentId,
                }),
              ),
            );
          }}
          onRecover={async (checkpointId) => {
            if (!(await canLeave())) throw Error("Recovery cancelled");
            await perform(async () =>
              loadSnapshot(
                await client.command<ProjectSnapshot>("project.recover", {
                  checkpointId,
                }),
              ),
            );
          }}
        />
      )}
      {lifecycle === "copy" && project && (
        <NativeCopyDialog
          busy={busy}
          onClose={() => setLifecycle(null)}
          onCopy={(offsetM) =>
            perform(async () => {
              await accept(
                await client.command<ProjectSnapshot>(
                  "entity.duplicate",
                  { entities: project.selection, offsetM },
                  project.context,
                ),
              );
            })
          }
        />
      )}
      {lifecycle === "balloon" && project && (
        <NativeBalloonImport
          client={client}
          project={project}
          entityId={balloonTarget}
          busy={busy}
          onClose={() => setLifecycle(null)}
          onImported={(p) => perform(async () => accept(p))}
        />
      )}
      {lifecycle === "originals" && project && (
        <NativeOriginals
          project={project}
          client={client}
          onClose={() => setLifecycle(null)}
        />
      )}
      {unsaved && (
        <NativeUnsavedReview
          busy={busy}
          onCancel={() => resolveLeave(false)}
          onSave={async () => {
            if (await perform(save)) resolveLeave(true);
          }}
          onDiscard={async () => {
            if (project)
              await perform(async () =>
                accept(
                  await client.command<ProjectSnapshot>(
                    "project.discard",
                    {},
                    project.context,
                  ),
                ),
              );
            resolveLeave(true);
          }}
        />
      )}
      {help && (
        <LifecycleModal
          title="Controls and shortcuts"
          onClose={() => setHelp(false)}
        >
          {" "}
          <p>
            {t("Two fingers pan \u00B7 pinch zooms \u00B7 right-drag orbits.")}
          </p>
          <p>
            {t(
              "Click replaces the selection. Command/Ctrl-click adds or removes objects. Use Properties for acoustic inputs, and Edit selection for coordinate edits.",
            )}
          </p>
          <p>
            M · Move · R · Rotate · C · Copy · A · Receiver array · V · Select ·
            H · Pan · O · Orbit · Z · Zoom · F · Zoom selection · F3 · Snap · F7
            · Grid · Escape · Cancel / clear selection. Shortcuts stay inactive
            while typing.
          </p>
          <p>
            {t(
              "Panels share the workbench\u2019s float and separate-window controls. Geometry stays protected; acoustic inputs are saved to a separate project copy.",
            )}
          </p>
        </LifecycleModal>
      )}
      <footer className="status-bar native-footer">
        <span>
          {project
            ? project.entities.filter((e) =>
                [
                  "surface",
                  "source",
                  "point_receiver",
                  "surface_receiver",
                  "fitting_zone",
                  "volume",
                ].includes(e.ref.kind),
              ).length +
              " objects · " +
              project.selection.length +
              " selected"
            : "Open a project"}
        </span>
        <span className="status-spacer" />
        <button
          className={display.grid ? "active" : ""}
          onClick={() => setDisplay((d) => ({ ...d, grid: !d.grid }))}
        >
          {t("Grid")}
        </button>
        <button
          className={display.snap ? "active" : ""}
          title="Snap pointer placement to 0.25 m"
          onClick={() => setDisplay((d) => ({ ...d, snap: !d.snap }))}
        >
          {t("Snap")}
        </button>
        <span>{t("UCS: World")}</span>
        <span>{t("Units: m")}</span>
        {workspace === "model" && (
          <button
            className={panels.layout.worksheet.open ? "active" : ""}
            onClick={() =>
              panels.set("worksheet", { open: !panels.layout.worksheet.open })
            }
          >
            {t("Edit selection")}
          </button>
        )}
        <button
          title={
            desktop()
              ? "Desktop controls and shortcuts"
              : "Trackpad controls and shortcuts"
          }
          onClick={() => setHelp(true)}
        >
          <Icon name="info" size={12} />
          {t("Controls")}
        </button>
        <span role="status">
          {workspace === "results"
            ? "Captured results · read only"
            : busy
              ? "Working…"
              : !connected
                ? "Service unavailable"
                : ""}
        </span>
      </footer>
    </div>
  );
}
