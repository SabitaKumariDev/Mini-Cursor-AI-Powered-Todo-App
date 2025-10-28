// web/src/lib/api.ts
export const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

async function j<T>(r: Response): Promise<T> {
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return (await r.json()) as T;
}

/** ---------- Types ---------- */
export type BuildStartBody = {
  projectName: string;
  workspace: string;
  directoryName: string;
  techStack: string;
  features: string;
  notes?: string;
};

export type EnhanceBody = {
  projectDir: string;
  features: string;
  notes?: string;
};

export type LogsResponse = { next_index: number; lines: string[] };

export type PreviewStartResponse = { ok: true } | { ok: false; error?: string };
export type PreviewStatusResponse = { running: boolean; url?: string; dir?: string };

export type TreeResponse = { project_dir?: string; files: string[] };
export type FileResponse = { path: string; content: string };

/** ---------- Calls ---------- */
export async function startBuild(body: BuildStartBody) {
  return j(await fetch(`${API}/api/build/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }));
}

export async function startEnhance(body: EnhanceBody) {
  return j(await fetch(`${API}/api/build/enhance`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }));
}

export async function getLogs(fromIndex = 0) {
  return j<LogsResponse>(await fetch(`${API}/api/logs?from_index=${fromIndex}`));
}

export async function startPreview(): Promise<PreviewStartResponse> {
  const res = await fetch(`${API}/api/preview/start`, { method: "POST" });
  if (!res.ok) return { ok: false, error: `HTTP ${res.status}` };
  try { return await res.json(); } catch { return { ok: false, error: "Invalid JSON" }; }
}

export async function previewStatus(): Promise<PreviewStatusResponse> {
  try { return await j<PreviewStatusResponse>(await fetch(`${API}/api/preview/status`)); }
  catch { return { running: false }; }
}

export async function stopPreview() {
  return j(await fetch(`${API}/api/preview/stop`, { method: "POST" }));
}

export async function getTree() {
  return j<TreeResponse>(await fetch(`${API}/api/tree`));
}

export async function getFile(path: string) {
  return j<FileResponse>(await fetch(`${API}/api/file?path=${encodeURIComponent(path)}`));
}
