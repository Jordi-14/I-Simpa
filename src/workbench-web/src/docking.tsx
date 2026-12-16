import {
  setActivePanelDocument,
  registerPanelDocument,
} from "./panel-document";
import { desktop } from "./desktop-bridge";
import { pendingDrafts } from "./drafts";
import { LifecycleModal } from "./lifecycle-ui";
import React, {
  createContext,
  useContext,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import { createPortal } from "react-dom";
import { ExternalLink, Pin, PanelLeftClose, X, Move } from "lucide-react";
export { activePanelDocument } from "./panel-document";
export type PanelId =
  | "project"
  | "properties"
  | "worksheet"
  | "viewport"
  | "probe"
  | "job"
  | "room"
  | "materials"
  | "sources"
  | "calculation"
  | "calculation-project"
  | "result-details"
  | "run-history"
  | "reflection-paths"
  | "native-properties";
type Mode = "docked" | "floating" | "window";
interface State {
  side?: "left" | "right";
  mode: Mode;
  open: boolean;
  x: number;
  y: number;
  width: number;
  height: number;
}
const initial = (): Record<PanelId, State> =>
  Object.fromEntries(
    [
      "project",
      "properties",
      "worksheet",
      "viewport",
      "probe",
      "job",
      "room",
      "materials",
      "sources",
      "calculation",
      "calculation-project",
      "result-details",
      "run-history",
      "reflection-paths",
      "native-properties",
    ].map((id, i) => [
      id,
      {
        mode: ["room", "materials"].includes(id) ? "floating" : "docked",
        open: ![
          "room",
          "materials",
          "sources",
          "calculation-project",
          "run-history",
        ].includes(id),
        x: 80 + i * 25,
        y: 120 + i * 12,
        width: ["materials", "sources"].includes(id)
          ? 760
          : ["viewport", "reflection-paths"].includes(id)
            ? 850
            : 440,
        height: id === "worksheet" ? 320 : 600,
      },
    ]),
  ) as Record<PanelId, State>;
function read() {
  const defaults = initial();
  try {
    const saved = JSON.parse(
      localStorage.getItem("isimpa-lab-v2-panels") || "{}",
    );
    for (const id of Object.keys(defaults) as PanelId[])
      if (saved[id])
        defaults[id] = {
          ...defaults[id],
          ...saved[id],
          mode:
            saved[id].mode === "window" && desktop()?.panelWindows !== 1
              ? "floating"
              : saved[id].mode,
        };
  } catch {}
  return defaults;
}
interface Manager {
  layout: Record<PanelId, State>;
  right: PanelId;
  set: (id: PanelId, patch: Partial<State>) => void;
  show: (id: PanelId) => void;
  dock: (id: PanelId) => void;
  float: (id: PanelId) => void;
  reset: () => void;
  registerWindow: (id: PanelId, action: (() => void) | null) => void;
  openWindow: (id: PanelId) => void;
}
const Context = createContext<Manager | null>(null);
export const usePanels = () => useContext(Context)!;
export function PanelProvider({ children }: { children: React.ReactNode }) {
  const [layout, setLayout] = useState(read),
    [right, setRight] = useState<PanelId>("properties");
  useLayoutEffect(() => {
    const focus = () => {
      setActivePanelDocument(document);
    };
    window.addEventListener("pointerdown", focus, true);
    return () => window.removeEventListener("pointerdown", focus, true);
  }, []);
  const windowActions = useRef(new Map<PanelId, () => void>());
  const set = (id: PanelId, patch: Partial<State>) =>
    setLayout((old) => {
      const next = { ...old, [id]: { ...old[id], ...patch } };
      try {
        localStorage.setItem("isimpa-lab-v2-panels", JSON.stringify(next));
      } catch {}
      return next;
    });
  const dock = (id: PanelId) => {
    set(id, { open: true, mode: "docked" });
    if (
      [
        "properties",
        "room",
        "materials",
        "sources",
        "native-properties",
      ].includes(id)
    )
      setRight(id);
  };
  const value: Manager = {
    layout,
    right,
    set,
    registerWindow: (id, action) => {
      if (action) windowActions.current.set(id, action);
      else windowActions.current.delete(id);
    },
    openWindow: (id) => windowActions.current.get(id)?.(),
    show: (id) => {
      set(id, { open: true });
      if (layout[id].mode === "window") windowActions.current.get(id)?.();
      if (
        layout[id].mode === "docked" &&
        [
          "properties",
          "room",
          "materials",
          "sources",
          "native-properties",
        ].includes(id)
      )
        setRight(id);
    },
    dock,
    float: (id) => set(id, { open: true, mode: "floating" }),
    reset: () => {
      const next = initial();
      for (const draft of pendingDrafts()) {
        const id = draft.owner as PanelId;
        if (id && next[id]) next[id].open = true;
      }
      setLayout(next);
      setRight("properties");
      localStorage.removeItem("isimpa-lab-v2-panels");
    },
  };
  return <Context.Provider value={value}>{children}</Context.Provider>;
}
export function DockablePanel({
  id,
  title,
  className = "",
  children,
  onSwap,
  activeWhenDocked = true,
  dockTarget,
  panelChoices,
  busy = false,
}: {
  id: PanelId;
  title: string;
  className?: string;
  children: React.ReactNode;
  onSwap?: () => void;
  activeWhenDocked?: boolean;
  dockTarget?: HTMLElement | null;
  panelChoices?: { id: PanelId; label: string }[];
  busy?: boolean;
}) {
  const manager = usePanels(),
    state = manager.layout[id],
    host = useRef<HTMLDivElement>(null),
    popup = useRef<Window | null>(null);
  const [closing, setClosing] = useState(false);
  const closePanel = () =>
    manager.set(id, {
      open: false,
      ...(state.mode === "window" ? { mode: "docked" as const } : {}),
    });
  const requestClose = () => {
    if (busy) return;
    if (pendingDrafts().some((d) => d.owner === id)) setClosing(true);
    else closePanel();
  };
  const [container] = useState(() => {
    const e = document.createElement("div");
    e.className = "dockable-container";
    return e;
  });
  const active =
    state.mode !== "docked" ||
    (activeWhenDocked &&
      (![
        "properties",
        "room",
        "materials",
        "sources",
        "native-properties",
      ].includes(id) ||
        manager.right === id ||
        (id === "native-properties" && manager.right === "properties")));
  const current = useRef(manager);
  current.current = manager;
  useLayoutEffect(() => {
    if (!state.open || !active) {
      container.remove();
      if ((!state.open || state.mode !== "window") && popup.current) {
        const previous = popup.current;
        popup.current = null;
        previous.close();
      }
      return;
    }
    if (state.mode === "window" && popup.current && !popup.current.closed) {
      popup.current.document.body.appendChild(container);
      container.className = "dockable-container satellite panel";
      container.style.cssText = "width:100vw;height:100dvh";
    }
    const placeFloating = () => {
      if (container.parentNode !== document.body)
        document.body.appendChild(container);
      container.className = "dockable-container floating panel";
      const width = Math.min(state.width, innerWidth - 24),
        height = Math.min(state.height, innerHeight - 30);
      container.style.cssText = `left:${Math.max(12, Math.min(state.x, innerWidth - width - 12))}px;top:${Math.max(12, Math.min(state.y, innerHeight - height - 12))}px;width:${width}px;height:${height}px`;
    };
    if (state.mode === "floating") placeFloating();
    else if (state.mode !== "window" && (dockTarget || host.current)) {
      (dockTarget || host.current)!.appendChild(container);
      container.className = "dockable-container";
      container.style.cssText = "";
    }
    if (state.mode !== "window" && popup.current) {
      const previous = popup.current;
      registerPanelDocument(id, null);
      popup.current = null;
      previous.close();
    }
    window.dispatchEvent(
      new CustomEvent("isimpa-panel-mounted", { detail: { id } }),
    );
    if (state.mode === "floating") {
      window.addEventListener("resize", placeFloating);
      return () => window.removeEventListener("resize", placeFloating);
    }
  }, [state, active, container, dockTarget]);
  useLayoutEffect(
    () => () => {
      if (popup.current) {
        const previous = popup.current;
        popup.current = null;
        previous.close();
      }
      container.remove();
    },
    [container],
  );
  const openWindow = () => {
    if (popup.current && !popup.current.closed) {
      popup.current.focus();
      manager.set(id, { mode: "window", open: true });
      return;
    }
    const w = window.open(
      "",
      "isimpa-panel-" + id,
      `popup,width=${Math.round(state.width)},height=${Math.round(state.height)}`,
    );
    if (!w) {
      manager.float(id);
      return;
    }
    popup.current = w;
    registerPanelDocument(id, w);
    w.name = "isimpa-panel-" + id;
    w.document.head.replaceChildren();
    document
      .querySelectorAll('style,link[rel="stylesheet"]')
      .forEach((e) => w.document.head.appendChild(e.cloneNode(true)));
    w.document.title = `${title} · I-Simpa`;
    w.document.body.style.margin = "0";
    w.document.body.className = "panel-window";
    setActivePanelDocument(w.document);
    if (desktop()?.panelWindows === 1)
      void desktop()!
        .request("panel-window", { id, title })
        .catch(() => {});
    const reportEditing = () =>
      setTimeout(() => {
        if (!w.closed && desktop()?.panelWindows === 1)
          void desktop()!
            .request("panel-editing-context", {
              id,
              textEditing: !!w.document.activeElement?.closest(
                "input,textarea,[contenteditable=true]",
              ),
            })
            .catch(() => {});
      }, 0);
    w.document.addEventListener("focusin", reportEditing);
    w.document.addEventListener("focusout", reportEditing);
    w.addEventListener("focus", reportEditing);
    w.addEventListener(
      "pointerdown",
      () => {
        setActivePanelDocument(w.document);
      },
      true,
    );
    for (const type of ["keydown", "keyup"])
      w.addEventListener(type, (event) => {
        const e = event as KeyboardEvent;
        const lifecycleKey =
          (e.ctrlKey || e.metaKey) &&
          ["s", "o", "n"].includes(e.key.toLowerCase());
        if (
          (e.target as HTMLElement)?.closest?.(
            "input,textarea,select,dialog,[contenteditable=true]",
          ) &&
          !lifecycleKey
        )
          return;
        const forwarded = new KeyboardEvent(type, {
          key: e.key,
          code: e.code,
          altKey: e.altKey,
          ctrlKey: e.ctrlKey,
          metaKey: e.metaKey,
          shiftKey: e.shiftKey,
          cancelable: true,
        });
        Object.defineProperty(forwarded, "panelTarget", { value: e.target });
        if (!window.dispatchEvent(forwarded)) e.preventDefault();
      });
    w.addEventListener("beforeunload", () => {
      if (popup.current === w) {
        const focused = w.document.activeElement as HTMLElement | null;
        setActivePanelDocument(document);
        popup.current = null;
        document.body.appendChild(container);
        current.current.dock(id);
        requestAnimationFrame(() => {
          if (focused?.isConnected && container.contains(focused))
            focused.focus({ preventScroll: true });
        });
      }
    });
    manager.set(id, { mode: "window", open: true });
  };
  const drag = (event: React.PointerEvent) => {
    if (
      state.mode !== "floating" ||
      (event.target as HTMLElement).closest("button")
    )
      return;
    event.preventDefault();
    const x = event.clientX,
      y = event.clientY,
      r = container.getBoundingClientRect(),
      owner = container.ownerDocument.defaultView!;
    event.currentTarget.setPointerCapture(event.pointerId);
    const move = (e: PointerEvent) =>
      manager.set(id, { x: r.x + e.clientX - x, y: r.y + e.clientY - y });
    const up = () => {
      owner.removeEventListener("pointermove", move);
      owner.removeEventListener("pointerup", up);
    };
    owner.addEventListener("pointermove", move);
    owner.addEventListener("pointerup", up);
  };
  const resize = (event: React.PointerEvent) => {
    event.preventDefault();
    const x = event.clientX,
      y = event.clientY,
      r = container.getBoundingClientRect(),
      owner = container.ownerDocument.defaultView!;
    event.currentTarget.setPointerCapture(event.pointerId);
    const move = (e: PointerEvent) =>
      manager.set(id, {
        width: Math.max(290, r.width + e.clientX - x),
        height: Math.max(200, r.height + e.clientY - y),
      });
    const up = () => {
      owner.removeEventListener("pointermove", move);
      owner.removeEventListener("pointerup", up);
    };
    owner.addEventListener("pointermove", move);
    owner.addEventListener("pointerup", up);
  };
  useLayoutEffect(() => {
    manager.registerWindow(id, openWindow);
    return () => manager.registerWindow(id, null);
  });
  useLayoutEffect(() => {
    if (
      state.open &&
      active &&
      state.mode === "window" &&
      !popup.current &&
      desktop()?.panelWindows === 1
    )
      openWindow();
  }, [state.open, state.mode, active]);
  useLayoutEffect(() => {
    if (popup.current && !popup.current.closed) {
      popup.current.document.title = title + " · I-Simpa";
      if (desktop()?.panelWindows === 1)
        void desktop()!
          .request("panel-window", { id, title })
          .catch(() => {});
    }
  }, [title]);
  useLayoutEffect(() => {
    const close = () => {
      const w = popup.current;
      popup.current = null;
      w?.close();
    };
    window.addEventListener("beforeunload", close);
    return () => window.removeEventListener("beforeunload", close);
  }, []);
  const compact =
    state.mode === "docked" &&
    ["worksheet", "viewport", "probe", "job"].includes(id);
  const body = (
    <>
      {!compact && (
        <div className="dockable-title" onPointerDown={drag}>
          <strong>
            {state.mode === "floating" && <Move size={12} />}{" "}
            {state.mode === "docked" && panelChoices ? (
              <select
                aria-label="Side panel"
                value={id}
                onChange={(e) => manager.dock(e.target.value as PanelId)}
              >
                {panelChoices.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.label}
                  </option>
                ))}
              </select>
            ) : state.mode === "docked" &&
              ["properties", "room", "materials", "sources"].includes(id) ? (
              <select
                aria-label="Side panel"
                value={id}
                onChange={(e) => manager.dock(e.target.value as PanelId)}
              >
                <option value="properties">Properties</option>
                <option value="room">Room Properties</option>
                <option value="materials">Materials</option>
                <option value="sources">Source editor</option>
              </select>
            ) : (
              title
            )}
          </strong>
          <div>
            {onSwap && state.mode === "docked" && (
              <button title="Move dock to the other side" onClick={onSwap}>
                <PanelLeftClose size={14} />
              </button>
            )}
            <button
              title={
                state.mode === "docked" ? `Float ${title}` : `Dock ${title}`
              }
              aria-label={
                state.mode === "docked" ? `Float ${title}` : `Dock ${title}`
              }
              onClick={() =>
                state.mode === "docked" ? manager.float(id) : manager.dock(id)
              }
            >
              <Pin size={14} />
            </button>
            <button
              title={`Open ${title} in a separate window`}
              aria-label={`Open ${title} in a separate window`}
              onClick={openWindow}
            >
              <ExternalLink size={14} />
            </button>
            {[
              "room",
              "materials",
              "sources",
              "calculation",
              "calculation-project",
              "result-details",
              "run-history",
              "reflection-paths",
            ].includes(id) && (
              <button
                title={`Close ${title}`}
                aria-label={`Close ${title}`}
                disabled={busy}
                onClick={requestClose}
              >
                <X size={14} />
              </button>
            )}
          </div>
        </div>
      )}
      <div className={"dockable-content dockable-" + id}>{children}</div>
      {state.mode === "floating" && (
        <button
          className="panel-size-grip"
          aria-label={`Resize ${title}`}
          onPointerDown={resize}
        />
      )}
    </>
  );
  return (
    <>
      {closing && (
        <LifecycleModal
          title={"Unsaved changes · " + title}
          onClose={() => setClosing(false)}
        >
          <p>
            Keep editing, or discard the unapplied changes before closing this
            panel.
          </p>
          <div className="native-actions">
            <button
              className="button primary"
              onClick={() => {
                setClosing(false);
                pendingDrafts()
                  .find((d) => d.owner === id)
                  ?.edit();
              }}
            >
              Keep editing
            </button>
            <button
              className="button"
              onClick={() => {
                pendingDrafts()
                  .filter((d) => d.owner === id)
                  .forEach((d) => d.discard());
                setClosing(false);
                closePanel();
              }}
            >
              Discard and close
            </button>
          </div>
        </LifecycleModal>
      )}
      {state.open &&
        active &&
        state.mode === "docked" &&
        dockTarget === undefined && (
          <div
            ref={host}
            className={"dockable-host " + className}
            data-panel={id}
          />
        )}
      {state.open && createPortal(body, container)}
    </>
  );
}

export function PanelControls({ id, title }: { id: PanelId; title: string }) {
  const manager = usePanels(),
    state = manager.layout[id];
  return (
    <span className="panel-inline-controls">
      <button
        title={state.mode === "docked" ? `Float ${title}` : `Dock ${title}`}
        aria-label={
          state.mode === "docked" ? `Float ${title}` : `Dock ${title}`
        }
        onClick={() =>
          state.mode === "docked" ? manager.float(id) : manager.dock(id)
        }
      >
        <Pin size={14} />
      </button>
      <button
        title={`Open ${title} in a separate window`}
        aria-label={`Open ${title} in a separate window`}
        onClick={() => manager.openWindow(id)}
      >
        <ExternalLink size={14} />
      </button>
    </span>
  );
}
