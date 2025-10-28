// web/src/pages/Build.tsx
import { useEffect, useRef, useState } from "react";
import {
  getLogs,
  startBuild,
  startEnhance,
  startPreview,
  getTree,
  previewStatus,
} from "../lib/api";
import StatusBadge from "../components/StatusBadge";

type Props = {
  onProjectDir: (dir: string) => void;
  onGoPreview: () => void;
};

type BusyKind = null | "build" | "enhance" | "preview";

export default function Build({ onProjectDir, onGoPreview }: Props) {
  /** ── Form ─────────────────────────────────────────────────────────── */
  const [projectName, setProjectName] = useState("Todo App");
  const [workspace, setWorkspace] = useState("C:\\DemoProjects");
  const [directoryName, setDirectoryName] = useState("todo-app");
  const [techStack, setTechStack] = useState("React + Vite + TypeScript + React Router");
  const [features, setFeatures] = useState("Add tasks, delete tasks; responsive UI");
  const [notes, setNotes] = useState("Keep components small and styled via a simple CSS file");

  /** ── UI state ─────────────────────────────────────────────────────── */
  const [logs, setLogs] = useState<string[]>([]);
  const [projectDir, setProjectDir] = useState("");
  const [busy, setBusy] = useState<BusyKind>(null);
  const [progress, setProgress] = useState<number | undefined>(undefined);
  const [statusText, setStatusText] = useState<string>("");

  /** ── Log polling internals (no duplicates) ────────────────────────── */
  const idxRef = useRef(0);            // authoritative from_index cursor
  const pollTimer = useRef<number>();  // setInterval handle
  const inFlight = useRef(false);      // avoid overlapping fetches

  useEffect(() => {
    startPolling();
    return () => stopPolling();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function startPolling() {
    stopPolling();
    pollTimer.current = window.setInterval(async () => {
      if (inFlight.current) return;
      inFlight.current = true;
      try {
        const res = await getLogs(idxRef.current);
        if (res.lines?.length) {
          appendLogs(res.lines);
          idxRef.current = res.next_index; // advance cursor only from server response
        }
      } catch {
        /* swallow transient network errors */
      } finally {
        inFlight.current = false;
      }
    }, 700);
  }

  function stopPolling() {
    if (pollTimer.current) {
      window.clearInterval(pollTimer.current);
      pollTimer.current = undefined;
    }
  }

  /** ── Progress parsing ──────────────────────────────────────────────── */
  function parseProgressMarkers(line: string) {
    // explicit progress from backend: [PROGRESS] 1..100
    if (line.startsWith("[PROGRESS]")) {
      const pct = parseInt(line.replace("[PROGRESS]", "").trim(), 10);
      if (!Number.isNaN(pct)) {
        setProgress(Math.max(0, Math.min(100, pct)));
      }
    }
    if (line.includes("[DONE]")) {
      setProgress(100);
      setBusy(null);
      setStatusText("");
    }
  }

  /** ── Heuristic progress (for when explicit markers aren’t present) ── */
  function estimateProgressHeuristics(chunk: string) {
    const lower = chunk.toLowerCase();

    if (busy === "build") {
      if (lower.includes("scaffolding project")) {
        setProgress((p) => Math.max(p ?? 0, 20));
        setStatusText("Scaffolding Vite app…");
      }
      if (lower.includes("npm install") || lower.includes("added ") && lower.includes("packages")) {
        setProgress((p) => Math.max(p ?? 0, 60));
        setStatusText("Installing dependencies…");
      }
    }

    if (busy === "enhance") {
      if (lower.includes("[plan]") || lower.includes("plan:")) {
        setProgress((p) => Math.max(p ?? 0, 15));
        setStatusText("Planning changes…");
      }
      if (lower.includes("write ") || lower.includes("[file]") || lower.includes("modify")) {
        setProgress((p) => Math.max(p ?? 0, 55));
        setStatusText("Applying file changes…");
      }
      if (lower.includes("npm install") || lower.includes("installing")) {
        setProgress((p) => Math.max(p ?? 0, 75));
        setStatusText("Installing new packages…");
      }
    }
  }

  /** ── Append logs + extract signals ─────────────────────────────────── */
  function appendLogs(newLines: string[]) {
    setLogs((prev) => [...prev, ...newLines]);

    // project_dir discovery (from OBSERVE payload)
    const joined = newLines.join("\n");
    const m = joined.match(/"project_dir":\s*"([^"]+)"/);
    if (m && !projectDir) {
      setProjectDir(m[1]);
      onProjectDir(m[1]);
    }

    // progress from explicit markers and heuristic fallbacks
    for (const line of newLines) parseProgressMarkers(line);
    estimateProgressHeuristics(joined);
  }

  /** ── Helpers ───────────────────────────────────────────────────────── */
  async function ensureProjectDir(): Promise<string | null> {
    if (projectDir) return projectDir;
    const t = await getTree();
    if (t.project_dir) {
      setProjectDir(t.project_dir);
      onProjectDir(t.project_dir);
      return t.project_dir;
    }
    return null;
  }

  /** ── Actions ───────────────────────────────────────────────────────── */
  async function handleStartBuild() {
    if (!workspace || !directoryName) {
      alert("Please provide Workspace (absolute path) and Directory Name.");
      return;
    }
    setBusy("build");
    setProgress(1);
    setStatusText("Starting build…");

    // new build = reset log buffer & cursor
    setLogs([]);
    idxRef.current = 0;

    try {
      await startBuild({ projectName, workspace, directoryName, techStack, features, notes });
      // logs + [PROGRESS]/[DONE] will stream via polling
    } catch (e: any) {
      setBusy(null);
      setProgress(undefined);
      setStatusText("");
      alert(`Build failed: ${e?.message || e}`);
    }
  }

  async function handleEnhance() {
    const dir = await ensureProjectDir();
    if (!dir) return alert("No project yet. Please run Start Build first.");
    if (!features?.trim() && !notes?.trim()) {
      return alert("Please describe the enhancement in Main Functionalities or Notes.");
    }

    setBusy("enhance");
    setProgress(1);
    setStatusText("Enhancing project…");

    try {
      await startEnhance({ projectDir: dir, features, notes });
      // progress driven by logs/markers
    } catch (e: any) {
      setBusy(null);
      setProgress(undefined);
      setStatusText("");
      alert(`Enhance failed: ${e?.message || e}`);
    }
  }

  async function handleStartPreview() {
    const dir = await ensureProjectDir();
    if (!dir) return alert("No project yet.");

    setBusy("preview");
    setProgress(undefined);
    setStatusText("Starting preview…");

    try {
      const r = await startPreview();
      if ((r as any).ok === false) {
        setBusy(null);
        setStatusText("");
        return alert((r as any).error || "Failed to start preview");
      }
      // wait for running status, then switch tab
      for (let i = 0; i < 60; i++) {
        const s = await previewStatus();
        if (s.running && s.url) {
          setBusy(null);
          setStatusText("");
          onGoPreview();
          return;
        }
        await new Promise((res) => setTimeout(res, 500));
      }
      setBusy(null);
      setStatusText("");
      alert("Preview didn’t start in time.");
    } catch (e: any) {
      setBusy(null);
      setStatusText("");
      alert(`Preview failed: ${e?.message || e}`);
    }
  }

  /** ── UI ────────────────────────────────────────────────────────────── */
  const badgeMsg =
    busy === "build"   ? (statusText || "Building project…") :
    busy === "enhance" ? (statusText || "Enhancing project…") :
    busy === "preview" ? (statusText || "Starting preview…") :
    "";

  return (
    <>
      {/* Bottom-right non-blocking progress badge */}
      <StatusBadge show={!!busy} label={badgeMsg} percent={progress} />

      <div className="grid grid-cols-2 gap-4">
        {/* Left column: form */}
        <div>
          <h3>Project Setup</h3>

          <label>Project Name</label>
          <input value={projectName} onChange={(e) => setProjectName(e.target.value)} />

          <label>Workspace (absolute path)</label>
          <input value={workspace} onChange={(e) => setWorkspace(e.target.value)} />

          <label>Directory Name</label>
          <input value={directoryName} onChange={(e) => setDirectoryName(e.target.value)} />

          <label>Tech Stack</label>
          <input value={techStack} onChange={(e) => setTechStack(e.target.value)} />

          <label>Main Functionalities</label>
          <textarea rows={3} value={features} onChange={(e) => setFeatures(e.target.value)} />

          <label>Extra Notes (optional)</label>
          <textarea rows={3} value={notes} onChange={(e) => setNotes(e.target.value)} />

          <div style={{ display: "flex", gap: 8, marginTop: 10 }}>
            <button onClick={handleStartBuild} disabled={busy === "build"}>
              {busy === "build" ? "Building…" : "Start Build"}
            </button>
            <button
              onClick={handleEnhance}
              disabled={busy === "enhance" || !projectDir}
              title={!projectDir ? "Build first" : ""}
            >
              {busy === "enhance" ? "Enhancing…" : "Enhance Project"}
            </button>
            <button onClick={handleStartPreview} disabled={busy === "preview"}>
              {busy === "preview" ? "Starting…" : "Start Preview"}
            </button>
          </div>

          <p style={{ fontSize: 12, opacity: 0.7, marginTop: 6 }}>
            Tip: choose a <b>new empty</b> workspace each time (e.g., <code>C:\Users\Public\react_workspace</code>)
          </p>
        </div>

        {/* Right column: logs */}
        <div>
          <h3>Live Logs</h3>
          <textarea
            readOnly
            rows={50}
            value={logs.join("\n")}
            style={{ width: "100%", fontFamily: "monospace" }}
          />
        </div>
      </div>
    </>
  );
}


