import { workbenchMenu, type WorkbenchMenuState } from "./workbench-menus";

export interface ApplicationCommand {
  id: string;
  label: string;
  enabled: boolean;
  checked?: boolean;
  reason?: string;
}
export interface ApplicationMenu {
  id: string;
  label: string;
  items: ApplicationCommand[];
}
export const applicationMenuNames = [
  "File",
  "Edit",
  "Create",
  "View",
  "Tools",
  "Help",
];

/** One command inventory for native menus and the compact browser fallback. */
export function nativeMenuRows(
  name: string,
  workspace: string,
  state: WorkbenchMenuState & {
    resultMode?: string;
    userTools?: { id: string; name: string; hook: string }[];
  } = {},
): string[][] {
  return [
    ...(name === "Tools"
      ? (state.userTools || [])
          .filter((t) => t.hook === "manual")
          .map((t) => ["user-tool:" + t.id, t.name, "code"])
      : []),
    ...workbenchMenu(name, workspace, { ...state, native: true }),
    ...(name === "File"
      ? [
          ["cad-layout", "Import CAD groups & receiving areas…", "layers"],
          ["export-legacy", "Export legacy .proj…", "download"],
        ]
      : []),
  ].filter(
    ([id]) =>
      !(
        name === "View" &&
        workspace !== "model" &&
        [
          "fit",
          "fit-selection",
          "viewport-panel",
          "table",
          "screenshot",
          "named-views",
        ].includes(id)
      ) &&
      !(
        name === "View" &&
        workspace === "results" &&
        state.resultMode !== "single" &&
        [
          "properties",
          "project-panel",
          "probe-panel",
          "dock-left",
          "dock-right",
        ].includes(id)
      ),
  );
}

export function nativeApplicationMenus(
  workspace: string,
  state: WorkbenchMenuState & {
    resultMode?: string;
    userTools?: { id: string; name: string; hook: string }[];
  },
  enabled: (id: string) => boolean,
  translate: (label: string) => string,
  disabledReason?: (id: string) => string,
): ApplicationMenu[] {
  return applicationMenuNames.map((name) => ({
    id: name,
    label: translate(name),
    items: nativeMenuRows(name, workspace, state).map(([id, label]) => ({
      id,
      label: translate(label.trim()),
      enabled: (name !== "Create" || workspace === "model") && enabled(id),
      reason:
        name === "Create" && workspace !== "model"
          ? "Switch to Model to create objects."
          : !enabled(id)
            ? disabledReason?.(id)
            : undefined,
    })),
  }));
}
