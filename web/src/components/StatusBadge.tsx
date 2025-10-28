// web/src/components/StatusBadge.tsx
// Bottom-right, non-blocking status with spinner + progress bar
export default function StatusBadge({
  show,
  label,
  percent,
}: {
  show: boolean;
  label: string;
  percent?: number; // 0..100, undefined = indeterminate
}) {
  if (!show) return null;
  const safe = typeof percent === "number" ? Math.max(0, Math.min(100, percent)) : undefined;

  return (
    <div
      style={{
        position: "fixed",
        right: 16,
        bottom: 16,
        minWidth: 220,
        padding: "10px 12px",
        borderRadius: 12,
        background: "rgba(11,18,32,.92)",
        color: "#fff",
        border: "1px solid #1f2937",
        boxShadow: "0 10px 24px rgba(0,0,0,.35)",
        pointerEvents: "none",
        zIndex: 80,
      }}
      aria-live="polite"
      aria-busy="true"
    >
      <div style={{ display: "flex", gap: 10, alignItems: "center", marginBottom: 8 }}>
        <div
          style={{
            width: 16,
            height: 16,
            border: "2px solid #6b7280",
            borderTopColor: "#22d3ee",
            borderRadius: "50%",
            animation: "spin .9s linear infinite",
          }}
        />
        <strong style={{ fontSize: 13 }}>{label}</strong>
      </div>

      <div style={{ height: 6, background: "#1f2937", borderRadius: 999, overflow: "hidden" }}>
        {typeof safe === "number" ? (
          <div
            style={{
              width: `${safe}%`,
              height: "100%",
              background: "linear-gradient(90deg,#22d3ee,#3b82f6)",
              transition: "width .25s ease",
            }}
          />
        ) : (
          <div
            style={{
              width: "30%",
              height: "100%",
              background: "linear-gradient(90deg,#22d3ee,#3b82f6)",
              animation: "indet 1.1s ease-in-out infinite",
            }}
          />
        )}
      </div>

      <style>
        {`@keyframes spin{to{transform:rotate(360deg)}}
          @keyframes indet{
            0%{transform:translateX(-120%)}
            50%{transform:translateX(60%)}
            100%{transform:translateX(120%)}
          }`}
      </style>
    </div>
  );
}
