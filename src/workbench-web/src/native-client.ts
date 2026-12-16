import {desktop} from './desktop-bridge';
import { WIRE_SCHEMA_SHA256, assertWireMessage, acceptsResultPage, verifyBinaryBuffer, type Command, type Reply, type Context, type BufferRef, type ProjectSnapshot, type MethodCapability, type Job, type Dataset, type EntityRef, type FrequencySelection } from './native-contract.generated';
export type { Context, ProjectSnapshot, MethodCapability, Job, Dataset, EntityRef };
export function wireArguments(value:unknown):unknown {if(Array.isArray(value))return value.map(wireArguments);if(value&&typeof value==='object')return Object.fromEntries(Object.entries(value).filter(([,v])=>v!==undefined).map(([k,v])=>[k,wireArguments(v)]));return value}
export class NativeClient {
    frontendHash='';
    backendHash='';
    sessionId = '';
    token = '';
    async connect() { const r = await fetch('/api/v1/session'); if (!r.ok)
        throw Error('Native Python service is unavailable'); const s = await r.json(); if (s.protocol !== 'isimpa.workbench/1'||s.schemaSha256!==WIRE_SCHEMA_SHA256)
        throw Error('Native service protocol is incompatible'); this.frontendHash=s.frontendSha256||'';this.backendHash=s.backendSha256||'';this.sessionId = s.sessionId; this.token = s.token; }
    async request(path: string, options: RequestInit = {}) { const r = await fetch(path, { ...options, headers: { Authorization: 'Bearer ' + this.token, ...options.headers } }); if (!r.ok) {
        const e = await r.json().catch(() => ({ error: r.statusText }));
        throw Error(e.error || r.statusText);
    } return r; }
    async command<T>(op: Command['op'], args: unknown, context?: Context): Promise<T> { const command = { protocol: 'isimpa.workbench/1', kind: 'command', sessionId: this.sessionId, requestId: crypto.randomUUID(), op, args:wireArguments(args), ...(context ? { context } : {}) }; assertWireMessage(command); const r = await this.request('/api/v1/commands', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(command) }); const reply: unknown = await r.json(); assertWireMessage(reply); if (reply.kind !== 'reply' || reply.requestId !== command.requestId || reply.op !== op || reply.sessionId !== this.sessionId)
        throw Error('Native reply does not match the request'); if (reply.status === 'error')
        throw Error(reply.error.message); return reply.result as T; }
    async upload(file: File) { const r = await this.request('/api/v1/assets', { method: 'POST', headers: { 'X-File-Name': encodeURIComponent(file.name) }, body: file }); return (await r.json()) as {
        assetId: string;
    }; }
    async buffer(ref: BufferRef) { const bytes = await (await this.request('/api/v1/buffers/' + ref.bufferId)).arrayBuffer(); await verifyBinaryBuffer(bytes, ref); return bytes; }
    async values(d: Dataset, bandId: string, generation: number, frequencySelection?:FrequencySelection,context?:Context) { if (d.kind === 'unavailable')
        throw Error(d.reason); const queryId = crypto.randomUUID(), values: (number | null)[] = []; let total = 1; while (values.length < total) {
        const q = { datasetId: d.datasetId, runId: d.runId, queryId, generation, bandId, offset: values.length, limit: 10000, ...(frequencySelection?{frequencySelection}:{}) };
        const page = await this.command<unknown>('result.query', q, context);
        if (!acceptsResultPage(page, q))
            throw Error('A stale result page was rejected');
        total = page.total;
        if (!page.values.length && values.length < total)
            throw Error('Native page did not advance');
        values.push(...page.values);
    } return values; }
    async download(asset: {
        assetId: string;
        name: string;
    }) { if(desktop()){await desktop()!.request('download',asset);return} const blob = await (await this.request('/api/v1/assets/' + asset.assetId)).blob(), url = URL.createObjectURL(blob), a = document.createElement('a'); a.href = url; a.download = asset.name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 2000); }
}
