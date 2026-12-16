import { useRef, useState } from 'react';
import { useDraftRegistration } from './drafts';

/** Capture the state before the first user edit, including edits made by buttons. */
export function useOwnedFormDraft<T>(owner: string, label: string, value: T, restore: (value: T) => void, enabled = true) {
    const current = useRef(value);
    current.current = value;
    const [baseline, setBaseline] = useState<{ value: T; serialized: string } | null>(null);
    const touch = () => {
        if (!enabled) return;
        // React may run the updater after an earlier state hook applies the edit.
        // Capture the pre-edit value in the event handler, not inside that updater.
        const beforeEdit = { value: current.current, serialized: JSON.stringify(current.current) };
        setBaseline(old => old || beforeEdit);
    };
    const accept = () => setBaseline(null);
    const discard = () => { if (baseline) restore(baseline.value); accept(); };
    useDraftRegistration(owner + '-form', !!baseline && baseline.serialized !== JSON.stringify(value), {
        owner, label, discard, edit: () => document.querySelector<HTMLElement>('.native-workspace-tools input, .native-workspace-tools textarea')?.focus(),
    });
    return { touch, accept };
}
