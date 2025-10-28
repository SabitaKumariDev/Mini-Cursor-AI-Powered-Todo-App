// web/src/pages/Preview.tsx
import { useEffect, useState } from "react";
import { previewStatus } from "../lib/api";

export default function Preview() {
  const [url, setUrl] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    (async () => {
      for (let i = 0; i < 60; i++) {
        const s = await previewStatus();
        if (!mounted) return;
        if (s.running && s.url) {
          setUrl(s.url);
          return;
        }
        await new Promise((r) => setTimeout(r, 500));
      }
    })();
    return () => { mounted = false; };
  }, []);

  if (!url) return <div>Waiting for preview…</div>;

  return (
    <div style={{ height: "calc(100vh - 80px)" }}>
      <div style={{ marginBottom: 8 }}>
        <a href={url} target="_blank" rel="noreferrer">Open in new tab</a>
      </div>
      <iframe title="app" src={url} style={{ width: "100%", height: "100%", border: "1px solid #ddd" }} />
    </div>
  );
}
