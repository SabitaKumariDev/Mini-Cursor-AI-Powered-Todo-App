// web/src/pages/Files.tsx
import { useEffect, useState } from "react";
import { getTree, getFile } from "../lib/api";

export default function Files() {
  const [files, setFiles] = useState<string[]>([]);
  const [selected, setSelected] = useState<string>("");
  const [content, setContent] = useState<string>("");

  useEffect(() => {
    (async () => {
      const t = await getTree();
      setFiles(t.files || []);
    })();
  }, []);

  async function openFile(path: string) {
    setSelected(path);
    try {
      const f = await getFile(path);
      setContent(f.content);
    } catch (e: any) {
      setContent(`Error reading file:\n${e?.message || e}`);
    }
  }

  return (
    <div className="grid grid-cols-2 gap-4">
      <div>
        <h3>Project Files</h3>
        <ul style={{ border: "1px solid #ddd", maxHeight: 880, overflow: "auto" }}>
          {files.map((f) => (
            <li key={f}>
              <button style={{ textAlign: "left", width: "100%" }} onClick={() => openFile(f)}>
                {f}
              </button>
            </li>
          ))}
        </ul>
      </div>
      <div>
        <h3>Preview: {selected || "—"}</h3>
        <textarea readOnly rows={60} value={content} style={{ width: "100%", fontFamily: "monospace" }} />
      </div>
    </div>
  );
}
