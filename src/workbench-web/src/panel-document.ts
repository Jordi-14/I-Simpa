let activeWindow: Window | undefined;
const panels = new Map<string, Window>();
function view(owner: Document | Window) {
  return (owner as Document).nodeType === 9
    ? (owner as Document).defaultView
    : (owner as Window);
}
export const activePanelDocument = () => {
  try {
    return activeWindow && !activeWindow.closed
      ? activeWindow.document
      : document;
  } catch {
    return document;
  }
};
export const setActivePanelDocument = (owner: Document | Window) => {
  activeWindow = view(owner) || undefined;
};
export const registerPanelDocument = (
  id: string,
  owner: Document | Window | null,
) => {
  const window = owner && view(owner);
  if (window) panels.set(id, window);
  else panels.delete(id);
};
export const activatePanelDocument = (id?: string | null) =>
  setActivePanelDocument((id && panels.get(id)) || document);
