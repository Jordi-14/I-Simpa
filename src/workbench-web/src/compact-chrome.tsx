import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Button, Icon } from "./components";
import { ContextMenu } from "./context-menu";
import type { ApplicationMenu } from "./native-menus";
import "./compact-chrome.css";

export function useToolbarWidth(parent = false) {
  const ref = useRef<HTMLDivElement>(null),
    [width, setWidth] = useState(Infinity);
  useLayoutEffect(() => {
    const e = parent ? ref.current?.parentElement : ref.current;
    if (!e) return;
    const update = () => setWidth(e.getBoundingClientRect().width);
    let observer: ResizeObserver;
    const observe = () => {
      observer?.disconnect();
      const owner = e.ownerDocument.defaultView || window;
      observer = new owner.ResizeObserver(update);
      update();
      observer.observe(e);
    };
    observe();
    window.addEventListener("isimpa-panel-mounted", observe);
    return () => {
      observer.disconnect();
      window.removeEventListener("isimpa-panel-mounted", observe);
    };
  }, [parent]);
  return { ref, width };
}

export interface OverflowAction {
  id: string;
  label: string;
  run: () => void;
  disabled?: boolean;
  active?: boolean;
}
export function ToolbarOverflow({
  actions,
  label = "More",
}: {
  actions: OverflowAction[];
  label?: string;
}) {
  const [open, setOpen] = useState(false),
    anchor = useRef<HTMLButtonElement>(null),
    root = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const close = (e: PointerEvent) => {
      if (!root.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("pointerdown", close);
    return () => document.removeEventListener("pointerdown", close);
  }, [open]);
  const rect = anchor.current?.getBoundingClientRect();
  return (
    <div ref={root} className="toolbar-overflow">
      <button
        ref={anchor}
        className="button"
        aria-label={label + " actions"}
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        {label}
        <Icon name="down" size={12} />
      </button>
      {open && (
        <ContextMenu
          className="context-menu toolbar-overflow-menu"
          style={{
            position: "fixed",
            left: Math.max(8, Math.min(rect?.left || 8, innerWidth - 250)),
            top: (rect?.bottom || 40) + 4,
            zIndex: 170,
          }}
          onClose={() => setOpen(false)}
        >
          {actions.map((a) => (
            <button
              key={a.id}
              role={a.active === undefined ? "menuitem" : "menuitemcheckbox"}
              aria-checked={a.active}
              disabled={a.disabled}
              onClick={() => {
                setOpen(false);
                a.run();
              }}
            >
              {a.active && <Icon name="check" size={13} />}
              <span>{a.label}</span>
            </button>
          ))}
        </ContextMenu>
      )}
    </div>
  );
}

export function ApplicationMenuButton({
  menus,
  onMenu,
}: {
  menus: ApplicationMenu[];
  onMenu: (name: string, anchor: DOMRect) => void;
}) {
  const [open, setOpen] = useState(false),
    button = useRef<HTMLButtonElement>(null),
    root = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const close = (e: PointerEvent) => {
      if (!root.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("pointerdown", close);
    return () => document.removeEventListener("pointerdown", close);
  }, [open]);
  return (
    <div ref={root} className="compact-application-menu">
      <button
        ref={button}
        className="button"
        aria-label="Application menu"
        title="Application menu"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        <Icon name="box" size={22} />
        <Icon name="down" size={11} />
      </button>
      {open && (
        <ContextMenu
          className="context-menu application-menu-categories main-menu"
          style={{
            position: "fixed",
            top: (button.current?.getBoundingClientRect().bottom || 40) + 4,
            left: 8,
            zIndex: 160,
          }}
          onClose={() => setOpen(false)}
        >
          <div className="context-menu-title">I-Simpa</div>
          {menus.map((m) => (
            <button
              key={m.id}
              role="menuitem"
              aria-haspopup="menu"
              onClick={() => {
                const r = button.current!.getBoundingClientRect();
                setOpen(false);
                onMenu(m.id, r);
              }}
            >
              {m.label}
              <Icon name="right" size={12} />
            </button>
          ))}
        </ContextMenu>
      )}
    </div>
  );
}
