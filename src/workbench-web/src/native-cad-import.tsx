import { t } from './native-i18n';
import './native.css';
import React, { useState } from 'react';
import type { NativeClient, ProjectSnapshot } from './native-client';
import type { CadLayoutPreview } from './native-contract.generated';
import { Button } from './components';
export function NativeCadImport({ client, project, onClose, onImported }: {
    client: NativeClient;
    project: ProjectSnapshot;
    onClose: () => void;
    onImported: (p: ProjectSnapshot) => Promise<void>;
}) {
    const [asset, setAsset] = useState(''), [name, setName] = useState(''), [preview, setPreview] = useState<CadLayoutPreview | null>(null), [spacing, setSpacing] = useState(.5), [busy, setBusy] = useState(false), [error, setError] = useState('');
    const read = async (file: File) => {
        setBusy(true);
        setError('');
        setPreview(null);
        try {
            const a = await client.upload(file);
            const p = await client.command<CadLayoutPreview>('project.cad_preview', { assetId: a.assetId }, project.context);
            setAsset(a.assetId);
            setName(file.name);
            setPreview(p);
        }
        catch (e) {
            setError((e as Error).message);
        }
        finally {
            setBusy(false);
        }
    };
    return <div className="modal-backdrop"><div className="panel native-cad-import" role="dialog" aria-modal="true" aria-label="Import CAD groups and receiving areas"><div className="panel-title">{t("Import CAD groups & receiving areas")}<Button disabled={busy} onClick={onClose}>×</Button></div><div className="native-cad-body"><label className="field">{t("DXF reference")}<input aria-label="CAD layout file" type="file" accept=".dxf" disabled={busy} onChange={e => {
            const f = e.target.files?.[0];
            if (f)
                void read(f);
        }}/></label><p className="micro">{t("Matches existing room faces to CAD layers. EASE-AREAS faces become mapping surfaces at their drawn coordinates.")}</p>{preview && <><strong>{name}</strong><dl><dt>{t("CAD faces matched")}</dt><dd>{preview.matchedSurfaces}</dd><dt>{t("Receiving areas")}</dt><dd>{preview.receivingAreas}</dd>{!!preview.triangularAreasMerged && <><dt>{t("Triangular regions joined")}</dt><dd>{preview.triangularAreasMerged}</dd><dt>{t("Original CAD pieces")}</dt><dd>{preview.rawReceivingAreas}</dd></>}<dt>{t("CAD layers")}</dt><dd>{preview.groups.length}</dd></dl><label className="field">{t("Grid spacing \u00B7 m")}<input aria-label="CAD mapping spacing" type="number" min="0.05" max="10" step="0.05" value={spacing} onChange={e => setSpacing(e.target.valueAsNumber)}/></label>{preview.warnings.length > 0 && <details><summary>{preview.warnings.length} {t("items to review")}</summary>{preview.warnings.map((w, i) => <p key={i}>{w}</p>)}</details>}<p className="micro">{t("Room geometry, materials and sources are retained. Polygon edges clip native grid cells; each piece keeps its calculated cell level.")}</p></>}{error && <p role="alert">{error}</p>}<div className="modal-actions"><Button disabled={busy} onClick={onClose}>{t("Cancel")}</Button><Button className="primary" disabled={busy || !preview || !Number.isFinite(spacing) || spacing < .05 || spacing > 10} onClick={async () => {
            if (!preview)
                return;
            setBusy(true);
            setError('');
            try {
                await onImported(await client.command<ProjectSnapshot>('project.cad_import', { assetId: asset, sourceSha256: preview.sourceSha256, gridSpacingM: spacing }, project.context));
            }
            catch (e) {
                setError((e as Error).message);
            }
            finally {
                setBusy(false);
            }
        }}>{busy ? 'Working…' : 'Import'}</Button></div></div></div></div>;
}
