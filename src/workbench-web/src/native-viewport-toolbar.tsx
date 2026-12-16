import { t } from "./native-i18n";
import React from "react";
import { Button, Icon } from "./components";
import { PanelControls } from "./docking";
import { useToolbarWidth } from "./compact-chrome";
import type { NativeDisplayOptions } from "./native-scene";
import type { SceneEngine } from "./scene";
export function NativeViewportToolbar({
  scene,
  display,
  onDisplay,
  split,
  onSplit,
  onMenu,
  original,
}: {
  scene: SceneEngine | null;
  display: NativeDisplayOptions;
  onDisplay: (patch: Partial<NativeDisplayOptions>) => void;
  split: boolean;
  onSplit: () => void;
  onMenu: (e: React.MouseEvent<HTMLButtonElement>) => void;
  original: boolean;
}) {
  const toolbar = useToolbarWidth(),
    compact = toolbar.width < 720;
  return (
    <div
      ref={toolbar.ref}
      className="viewport-toolbar responsive-viewport-toolbar"
    >
      <div className="view-buttons">
        {toolbar.width < 1000 ? (
          <select
            aria-label="Model view"
            value=""
            onChange={(e) =>
              scene?.view(e.target.value as "iso" | "top" | "front" | "right")
            }
          >
            <option value="" disabled>
              View
            </option>
            {[
              ["iso", "Isometric"],
              ["top", "Top"],
              ["front", "Front"],
              ["right", "Right"],
            ].map(([id, label]) => (
              <option key={id} value={id}>
                {label}
              </option>
            ))}
          </select>
        ) : (
          [
            ["Isometric", "iso"],
            ["Top", "top"],
            ["Front", "front"],
            ["Right", "right"],
          ].map(([label, id]) => (
            <button
              key={id}
              onClick={() =>
                scene?.view(id as "iso" | "top" | "front" | "right")
              }
            >
              {label}
            </button>
          ))
        )}
      </div>
      <div className="viewport-options">
        {!compact && (
          <div className="navigation-tools">
            <Button
              icon="fit"
              title="Zoom Extents"
              onClick={() => scene?.fit()}
            />
            <Button
              icon="split"
              active={split}
              title="Split model view"
              onClick={onSplit}
            />
            <Button
              icon="pan"
              active={display.tool === "pan"}
              title="Pan"
              onClick={() => onDisplay({ tool: "pan" })}
            />
            <Button
              icon="rotate"
              active={display.tool === "orbit"}
              title="Orbit"
              onClick={() => onDisplay({ tool: "orbit" })}
            />
            <Button
              icon="zoom"
              title="Zoom in"
              onClick={() => scene?.zoom(1.2)}
            />
            <Button
              icon="zoom-out"
              title="Zoom out"
              onClick={() => scene?.zoom(1 / 1.2)}
            />
          </div>
        )}
        <Button
          icon="layers"
          active={display.chooseBehind}
          onClick={() => onDisplay({ chooseBehind: !display.chooseBehind })}
        >
          {t("Choose behind")}
        </Button>
        {!compact && (
          <>
            <label className="color-mode">
              <span>{t("Color by")}</span>
              <select
                aria-label="Color by"
                value={display.colorBy}
                onChange={(e) =>
                  onDisplay({
                    colorBy: e.target.value as NativeDisplayOptions["colorBy"],
                  })
                }
              >
                <option value="material">{t("Material")}</option>
                <option value="group">{t("Group")}</option>
                {original && (
                  <option value="original">{t("Original CAD")}</option>
                )}
              </select>
            </label>
            <select
              aria-label="Visual style"
              value={display.style}
              onChange={(e) =>
                onDisplay({
                  style: e.target.value as NativeDisplayOptions["style"],
                })
              }
            >
              <option value="xray">{t("X-ray")}</option>
              <option value="solid">{t("Shaded")}</option>
              <option value="wire">{t("Wireframe")}</option>
            </select>
          </>
        )}
        <Button
          aria-haspopup="menu"
          onClick={onMenu}
          title="Display and navigation controls"
        >
          {t("Display")}
          <Icon name="down" size={12} />
        </Button>
        <PanelControls id="viewport" title="3D model" />
      </div>
    </div>
  );
}
