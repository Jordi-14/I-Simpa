import React from "react";
import { Button, Icon, type IconName } from "./components";
import {
  ToolbarOverflow,
  useToolbarWidth,
  type OverflowAction,
} from "./compact-chrome";
export type ResultMode = "single" | "compare" | "response";
export function ResultsRibbon({
  mode,
  onMode,
  canCompareValues,
  canCompareResponses,
  comparisonReason,
  reportReason,
  canReport,
  onReport,
  probeLabel = "Spectrum & values",
  probeOpen,
  onProbe,
  historyOpen,
  onHistory,
  detailsOpen,
  onDetails,
  onExportValues,
  onExportFigure,
  canExport = true,
  canInspect = true,
  inspectionVisible = true,
  detailsVisible = true,
  exportsVisible = true,
  figureLabel = "Export figure",
}: {
  mode: ResultMode;
  onMode: (mode: ResultMode) => void;
  canCompareValues: boolean;
  canCompareResponses: boolean;
  comparisonReason?: string;
  reportReason?: string;
  canReport: boolean;
  onReport: () => void;
  probeLabel?: string;
  probeOpen: boolean;
  onProbe: () => void;
  historyOpen: boolean;
  onHistory: () => void;
  detailsOpen: boolean;
  onDetails: () => void;
  onExportValues: () => void;
  onExportFigure: () => void;
  canExport?: boolean;
  canInspect?: boolean;
  inspectionVisible?: boolean;
  detailsVisible?: boolean;
  exportsVisible?: boolean;
  figureLabel?: string;
}) {
  const toolbar = useToolbarWidth(),
    compact = toolbar.width < 1180,
    narrow = toolbar.width < 850;
  const overflow: OverflowAction[] = [
    ...(narrow
      ? [
          {
            id: "responses",
            label: "Compare responses",
            run: () => onMode("response"),
            disabled: !canCompareResponses,
            active: mode === "response",
          },
          {
            id: "report",
            label: "Report",
            run: onReport,
            disabled: !canReport,
          },
        ]
      : []),
    {
      id: "history",
      label: "Run history",
      run: onHistory,
      active: historyOpen,
    },
    ...(exportsVisible
      ? [
          {
            id: "export-values",
            label: mode === "compare" ? "Export comparison" : "Export values",
            run: onExportValues,
            disabled: !canExport,
          },
          {
            id: "export-figure",
            label: figureLabel,
            run: onExportFigure,
            disabled: !canExport,
          },
        ]
      : []),
  ];
  return (
    <div
      ref={toolbar.ref}
      className="results-mode-bar"
      role="group"
      aria-label="Results mode"
    >
      <Button active={mode === "single"} onClick={() => onMode("single")}>
        Single run
      </Button>
      <Button
        icon="compare"
        active={mode === "compare"}
        disabled={!canCompareValues}
        title={
          !canCompareValues
            ? comparisonReason
            : "Compare captured maps and values"
        }
        onClick={() => onMode("compare")}
      >
        Compare values
      </Button>
      {!narrow && (
        <Button
          active={mode === "response"}
          disabled={!canCompareResponses}
          title={
            !canCompareResponses
              ? comparisonReason
              : "Compare captured receiver responses"
          }
          onClick={() => onMode("response")}
        >
          Compare responses
        </Button>
      )}
      {!narrow && (
        <Button
          disabled={!canReport}
          title={
            !canReport
              ? reportReason || "Capture a run to build a report"
              : undefined
          }
          onClick={onReport}
        >
          Report
        </Button>
      )}
      <span className="results-toolbar-spacer" />
      {inspectionVisible && (
        <Button
          icon="chart"
          active={probeOpen}
          disabled={!canInspect}
          onClick={onProbe}
        >
          {probeLabel}
        </Button>
      )}
      {!compact && (
        <Button icon="layers" active={historyOpen} onClick={onHistory}>
          Run history
        </Button>
      )}
      {detailsVisible && (
        <Button icon="properties" active={detailsOpen} onClick={onDetails}>
          Result details
        </Button>
      )}
      {exportsVisible && !compact && (
        <>
          <Button
            icon="download"
            disabled={!canExport}
            onClick={onExportValues}
          >
            {mode === "compare" ? "Export comparison" : "Export values"}
          </Button>
          <Button
            icon="download"
            disabled={!canExport}
            onClick={onExportFigure}
          >
            {figureLabel}
          </Button>
        </>
      )}
      {compact && <ToolbarOverflow actions={overflow} />}
    </div>
  );
}
export function ModelRibbon({
  tool = "select",
  filter,
  onFilter,
  onCommand,
  onMenu,
  canUndo,
  canRedo,
  disabled = {},
  end,
  openMenu,
}: {
  tool?: string;
  filter: string;
  onFilter: (value: string) => void;
  onCommand: (command: string) => void;
  onMenu: (menu: string, event: React.MouseEvent<HTMLButtonElement>) => void;
  canUndo: boolean;
  canRedo: boolean;
  disabled?: Record<string, string | undefined>;
  end?: React.ReactNode;
  openMenu?: string;
}) {
  const toolbar = useToolbarWidth(true),
    narrow = toolbar.width < 940;
  const action = (id: string, label: string, icon: IconName) => (
    <Button
      icon={icon}
      active={tool === id}
      disabled={!!disabled[id]}
      title={disabled[id]}
      onClick={() => onCommand(id)}
    >
      {label}
    </Button>
  );
  return (
    <>
      <div ref={toolbar.ref} className="ribbon-group">
        <Button
          className="command-menu-trigger"
          icon="plus"
          aria-haspopup="menu"
          aria-expanded={openMenu === "Create"}
          onClick={(e) => onMenu("Create", e)}
        >
          Create
          <Icon name="down" size={12} />
        </Button>
        {action("select", "Select", "select")}
        <select
          className="filter-select"
          aria-label="Selection filter"
          value={filter}
          onChange={(e) => onFilter(e.target.value)}
        >
          {[
            ["all", "All objects"],
            ["surface", "Surfaces only"],
            ["source", "Sources only"],
            ["receiver", "Point receivers only"],
            ["mapping", "Mapping surfaces only"],
            ["volume", "Volumes only"],
          ].map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>
      <div className="ribbon-group">
        {narrow ? (
          <ToolbarOverflow
            label="Tools"
            actions={["move", "rotate", "copy", "measure"].map((id) => ({
              id,
              label: id[0].toUpperCase() + id.slice(1),
              run: () => onCommand(id),
              disabled: !!disabled[id],
            }))}
          />
        ) : (
          <>
            {action("move", "Move", "move")}
            {action("rotate", "Rotate", "rotate")}
            {action("copy", "Copy", "copy")}
            {action("measure", "Measure", "measure")}
          </>
        )}
      </div>
      <div className="ribbon-group">
        <Button
          className="command-menu-trigger"
          icon="properties"
          aria-haspopup="menu"
          aria-expanded={openMenu === "Project data"}
          onClick={(e) => onMenu("Project data", e)}
        >
          Project data
          <Icon name="down" size={12} />
        </Button>
        <Button icon="checks" onClick={() => onCommand("checks")}>
          Check model
        </Button>
      </div>
      <div className="ribbon-end">
        <Button
          icon="undo"
          title="Undo"
          disabled={!canUndo}
          onClick={() => onCommand("undo")}
        />
        <Button
          icon="redo"
          title="Redo"
          disabled={!canRedo}
          onClick={() => onCommand("redo")}
        />
        {end}
      </div>
    </>
  );
}
export function CalculationRibbon({
  onModel,
  onReview,
  onRun,
  blocked,
  preparing,
  queue,
  referenceOpen,
  onReference,
  detailsOpen,
  onDetails,
  methodLabel = "SPPS",
  panelsVisible = true,
}: {
  methodLabel?: string;
  panelsVisible?: boolean;
  onModel: () => void;
  onReview: () => void;
  onRun: () => void;
  blocked: boolean;
  preparing: boolean;
  queue: boolean;
  referenceOpen: boolean;
  onReference: () => void;
  detailsOpen: boolean;
  onDetails: () => void;
}) {
  return (
    <>
      <div className="ribbon-group">
        <Button icon="box" onClick={onModel}>
          Back to Model
        </Button>
        <Button icon="checks" onClick={onReview}>
          Review checks
        </Button>
        <Button
          icon="play"
          className="primary"
          disabled={blocked}
          onClick={onRun}
        >
          {preparing
            ? "Preparing…"
            : queue
              ? "Queue " + methodLabel
              : "Run " + methodLabel}
        </Button>
      </div>
      {panelsVisible && (
        <div className="ribbon-end calculation-panel-actions">
          <Button icon="layers" active={referenceOpen} onClick={onReference}>
            Project reference
          </Button>
          <Button icon="properties" active={detailsOpen} onClick={onDetails}>
            Calculation details
          </Button>
        </div>
      )}
    </>
  );
}
