import {t} from './native-i18n';
import React from 'react';
import type { Entity } from './native-contract.generated';
/** Inspect retained native fields without advertising an unsupported editor. */
export function NativeStoredProperties({ properties, title = 'Stored properties', open = false }: {
    properties: Entity['properties'];
    title?: string;
    open?: boolean;
}) {
    if (!properties.length)
        return null;
    return <details className="native-stored-properties" open={open || undefined}><summary>{title} · {properties.length}</summary><p className="micro">{t("Read-only project values and computed fields. Editable properties appear in the editor above.")}</p><div className="native-stored-properties-scroll"><table className="data-table"><thead><tr><th>{t("Property")}</th><th>{t("Stored value")}</th></tr></thead><tbody>{properties.map(p => <tr key={p.spec.key} data-native-stored-property={p.spec.key}><th title={p.spec.key}>{p.spec.label}<small>{p.spec.key}</small></th><td>{p.value === null ? 'Unavailable' : typeof p.value === 'boolean' ? (p.value ? 'Yes' : 'No') : String(p.value)}{p.spec.unit && <small> {p.spec.unit}</small>}</td></tr>)}</tbody></table></div></details>;
}
