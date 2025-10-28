// web/src/components/BusyOverlay.tsx
export default function BusyOverlay({ show, label }: { show: boolean; label?: string }) {
  if (!show) return null;
  return (
    <div style={overlay}>
      <div style={card}>
        <div style={spinner} aria-hidden />
        <div style={{ fontWeight: 700, marginTop: 8 }}>{label || "Working…"}</div>
        <div style={{ opacity: 0.7, fontSize: 12, marginTop: 4 }}>This can take a minute. Please wait…</div>
      </div>
    </div>
  );
}

const overlay: React.CSSProperties = {
  position: "fixed",
  inset: 0,
  background: "rgba(0,0,0,.35)",
  display: "grid",
  placeItems: "center",
  zIndex: 50,
  backdropFilter: "blur(2px)",
};

const card: React.CSSProperties = {
  background: "#0b1220",
  color: "#e5e7eb",
  border: "1px solid #1f2937",
  padding: "18px 24px",
  borderRadius: 12,
  boxShadow: "0 10px 30px rgba(0,0,0,.35)",
  display: "grid",
  placeItems: "center",
};

const spinner: React.CSSProperties = {
  width: 26,
  height: 26,
  border: "3px solid #334155",
  borderTopColor: "#0ea5e9",
  borderRadius: "50%",
  animation: "spin 0.9s linear infinite",
} as any;

// global CSS if you don't have it already
const style = document.createElement("style");
style.innerHTML = `@keyframes spin{to{transform:rotate(360deg)}}`;
document.head.appendChild(style);
