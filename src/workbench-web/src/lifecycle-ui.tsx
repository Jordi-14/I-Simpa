import { activePanelDocument } from "./panel-document";
import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
export function LifecycleModal({
  title,
  onClose,
  children,
  wide = false,
  busy = false,
}: {
  title: string;
  onClose: () => void;
  children: React.ReactNode;
  wide?: boolean;
  busy?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null),
    [owner, setOwner] = useState(activePanelDocument),
    [container] = useState(() => owner.createElement("div"));
  useLayoutEffect(() => {
    const previous = owner.activeElement as HTMLElement | null;
    owner.body.appendChild(container);
    ref.current?.showModal();
    const recover = () => setOwner(document);
    if (owner !== document)
      owner.defaultView?.addEventListener("beforeunload", recover);
    return () => {
      owner.defaultView?.removeEventListener("beforeunload", recover);
      ref.current?.close();
      container.remove();
      if (previous?.isConnected) previous.focus({ preventScroll: true });
    };
  }, [owner, container]);
  return createPortal(
    <dialog
      ref={ref}
      className={"lifecycle-modal " + (wide ? "wide" : "")}
      aria-label={title}
      onCancel={(event) => {
        event.preventDefault();
        if (!busy) onClose();
      }}
    >
      <header>
        <h2>{title}</h2>
        <button
          type="button"
          aria-label={"Close " + title}
          disabled={busy}
          onClick={onClose}
        >
          ×
        </button>
      </header>
      {children}
    </dialog>,
    container,
  );
}
