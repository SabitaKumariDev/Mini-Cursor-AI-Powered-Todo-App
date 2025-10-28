// web/src/App.tsx
import { useState } from "react";
import Build from "./pages/Build";
import Preview from "./pages/Preview";
import Files from "./pages/Files";

export default function App() {
  const [tab, setTab] = useState<"build" | "preview" | "files">("build");
  const [projectDir, setProjectDir] = useState<string>("");

  return (
    <div style={{ padding: 12, fontFamily: "Inter, system-ui, Arial" }}>
      <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
        <strong>Prompt → React Web GUI</strong>
        <button onClick={() => setTab("build")}>Build</button>
        <button onClick={() => setTab("preview")}>Preview</button>
        <button onClick={() => setTab("files")}>Files</button>
        <div style={{ marginLeft: "auto", opacity: 0.7, fontSize: 12 }}>
          {projectDir ? `Project: ${projectDir}` : "No project yet"}
        </div>
      </div>

      {tab === "build"   && <Build   onProjectDir={setProjectDir} onGoPreview={() => setTab("preview")} />}
      {tab === "preview" && <Preview />}
      {tab === "files"   && <Files />}
    </div>
  );
}
