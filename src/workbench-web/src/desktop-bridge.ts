import type { Context, ProjectSnapshot } from "./native-client";
import { useEffect, useState } from "react";
import type { ApplicationMenu } from "./native-menus";
export interface DesktopReply {
  cancelled?: boolean;
  project?: ProjectSnapshot;
  path?: string;
}
declare global {
  interface Window {
    isimpaDesktop?: {
      panelWindows?: number;
      request<T = DesktopReply>(op: string, args?: unknown): Promise<T>;
    };
    __isimpaDesktopState?: () => {
      dirty: boolean;
      drafts: number;
      busy: boolean;
      activeJobs: number;
    };
    __isimpaDesktopSaveForClose?: () => Promise<boolean>;
  }
}
export const desktop = () =>
  typeof window === "undefined" ? undefined : window.isimpaDesktop;
export const desktopSave = (context: Context, name: string, force = false) =>
  desktop()!.request<DesktopReply>("save", { context, name, force });

/** Old hosts keep the application-menu fallback until they accept this protocol. */
export function useDesktopMenus(menus: ApplicationMenu[]) {
  const [ready, setReady] = useState(false),
    definition = JSON.stringify(menus);
  useEffect(() => {
    const host = desktop();
    if (!host) return;
    let cancelled = false;
    void host
      .request<{ version: number }>("menus", {
        version: 1,
        menus: JSON.parse(definition),
      })
      .then((r) => {
        if (!cancelled) setReady(r.version === 1);
      })
      .catch(() => {
        if (!cancelled) setReady(false);
      });
    return () => {
      cancelled = true;
    };
  }, [definition]);
  useEffect(() => {
    const host = desktop();
    if (!host || !ready) return;
    const update = () => {
      void host
        .request("editing-context", {
          textEditing: !!document.activeElement?.closest(
            "input,textarea,[contenteditable=true]",
          ),
        })
        .catch(() => {});
    };
    document.addEventListener("focusin", update);
    document.addEventListener("focusout", update);
    update();
    return () => {
      document.removeEventListener("focusin", update);
      document.removeEventListener("focusout", update);
    };
  }, [ready]);
  return ready;
}
