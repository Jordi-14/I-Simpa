import type { ProjectSnapshot, WorkspaceReport } from './native-contract.generated';

export function consoleExport(report: WorkspaceReport, project: ProjectSnapshot, exportedAt = new Date().toISOString()) {
    return JSON.stringify({ format: 'isimpa.console/1', exportedAt, project: { name: project.name, context: project.context }, columns: report.columns, records: report.rows.map(row => ({ id: row.id, values: row.values })) }, null, 2) + '\n';
}

export function downloadConsole(report: WorkspaceReport, project: ProjectSnapshot) {
    const url = URL.createObjectURL(new Blob([consoleExport(report, project)], { type: 'application/json;charset=utf-8' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'isimpa-console.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
}
