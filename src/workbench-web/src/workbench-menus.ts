import { modelCreateCommands, projectDataCommands } from "./model-commands";
export interface WorkbenchMenuState {
  native?: boolean;
  undoLabel?: string;
  redoLabel?: string;
  tableVisible?: boolean;
  savedPaths?: boolean;
}
/** Presentation inventory shared by design and native adapters. Bindings live outside it. */
export function workbenchMenu(
  name: string | undefined,
  workspace: string,
  state: WorkbenchMenuState = {},
): string[][] {
  const menus: Record<string, string[][]> = {
    Display: [
      ["hide", "Hide selection", "hidden"],
      ["isolate", "Isolate selection", "isolate"],
      ["show-all", "Show all objects", "eye"],
      ["normal-visibility", "Selected face normals", "checks"],
      ["aim-visibility", "Source aiming guides", "aim"],
      ["faces-both", "Show both face sides", "layers"],
      ["faces-front", "Show front faces only", "layers"],
      ["faces-back", "Show back faces only", "layers"],
    ],
    Create: modelCreateCommands,
    "Project data": projectDataCommands,
    Sources: [
      ["new-source", "New source…", "source"],
      ["source-line", "Create line of sources…", "array"],
      ["import-sources", "Import sources / models…", "open"],
      ["source", "Source editor…", "source"],
    ],
    File: [
      ["new-project", "New project…", "plus"],
      ["open", "Open project…", "open"],
      ["projects", "Recent projects…", "open"],
      ["save", "Save project file", "save"],
      ["save-as", "Save project file as…", "save"],
      ["import-geometry", "Import geometry…", "box"],
      ["update-geometry", "Update geometry…", "layers"],
      ["scenarios", "Scenarios…", "compare"],
      ["original-imports", "Original imports…", "open"],
      ["recovery", "Recovery…", "undo"],
      ["examples", "Examples & lifecycle demo…", "box"],
    ],
    Edit: [
      ["undo", "Undo " + (state.undoLabel || ""), "undo"],
      ["redo", "Redo " + (state.redoLabel || ""), "redo"],
      ["copy", "Copy selected objects", "copy"],
      ["delete", "Delete selection", "delete"],
    ],
    View: [
      ["fit", "Zoom Extents", "fit"],
      ["fit-selection", "Zoom Selection", "isolate"],
      [
        "properties",
        workspace === "calculate"
          ? "Calculation details"
          : workspace === "results"
            ? "Result details"
            : "Show Properties",
        "properties",
      ],
      [
        "project-panel",
        workspace === "calculate"
          ? "Project reference"
          : workspace === "results"
            ? "Run history"
            : "Project structure",
        "layers",
      ],
      ["named-views", "Named views & interior inspection…", "box"],
      ["reset-panels", "Restore panel layout", "pin"],
      ["viewport-panel", "Float 3D model", "box"],
      ["probe-panel", "Receiver plot and values", "chart"],
      ["job-panel", "Calculations", "play"],
      [
        "dock-left",
        workspace === "calculate"
          ? "Dock calculation details left"
          : workspace === "results"
            ? "Dock result details left"
            : "Dock Properties left",
        "left",
      ],
      [
        "dock-right",
        workspace === "calculate"
          ? "Dock calculation details right"
          : workspace === "results"
            ? "Dock result details right"
            : "Dock Properties right",
        "dockright",
      ],
      [
        "table",
        state.tableVisible
          ? "Hide selection worksheet"
          : "Show selection worksheet",
        "array",
      ],
      ["screenshot", "Save model image", "download"],
      ["help", "Controls and shortcuts…", "command"],
    ],
    Tools: [
      ...(!state.native
        ? [["native-project", "Native workbench…", "box"]]
        : []),
      ...(workspace === "model"
        ? [
            ["groups", "Groups…", "layers"],
            ["region-tools", "Region tools…", "box"],
            ["geometry-tools", "Geometry tools…", "box"],
            ["receiver-properties", "Receiver properties…", "receiver"],
            ["scene-binding", "Scene bindings…", "box"],
            ["signals", "Signal routing & processing…", "source"],
            ["source", "Source editor…", "source"],
            ["measure", "Measure distance", "measure"],
            ["checks", "Check model setup…", "checks"],
            ["store-set", "Store selection set…", "layers"],
          ]
        : workspace === "calculate"
          ? [
              [
                "method-configurations",
                "Calculation configurations…",
                "properties",
              ],
              ["classical", "Classical theory…", "chart"],
              ["meshing", "Meshing…", "box"],
              ["signals", "Signal routing & processing…", "source"],
              ["parameter-studies", "Parameter studies…", "chart"],
            ]
          : [
              ["result-catalog", "Result catalog…", "layers"],
              ["reference-data", "Reference data…", "chart"],
              [
                "chart-tools",
                state.savedPaths
                  ? "Echogram & reflection paths"
                  : "Charts & time inspection…",
                "chart",
              ],
              ["parameter-studies", "Parameter studies…", "chart"],
            ]),
      ["extensions", "Console & extensions…", "code"],
      ["preferences", "Preferences…", "properties"],
    ],
    Help: [
      ["help", "Controls and shortcuts", "command"],
      ["acceptance", "Human acceptance…", "checks"],
      ["offline-manual", "Offline reference manual…", "open"],
      ["about", "About I-Simpa…", "info"],
    ],
  };
  return (
    menus[name || ""] || [
      ["properties", "Properties", "properties"],
      ["transform", "Numerical transform…", "move"],
      ["copy", "Copy", "copy"],
      ["similar", "Select Similar", "select"],
      ["material", "Assign Material…", "layers"],
      ["hide", "Hide Selected", "hidden"],
      ["isolate", "Isolate Selected", "isolate"],
      ["show-all", "Show All", "eye"],
      ["fit-selection", "Zoom Selection", "fit"],
      ["store-set", "Store Selection…", "layers"],
    ]
  ).map((row) => [...row]);
}
