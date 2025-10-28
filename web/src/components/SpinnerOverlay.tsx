// web/src/components/SpinnerOverlay.tsx
import React from "react";

interface SpinnerOverlayProps {
  message?: string;
}

  export default function SpinnerOverlay({ message = "Processing..." }: { message?: string }) {
  return (
    <div
      style={{
        position: "fixed",
        right: 16,
        bottom: 16,
        display: "inline-flex",
        alignItems: "center",
        gap: 8,
        padding: "8px 12px",
        borderRadius: 12,
        background: "rgba(11,18,32,.9)",
        color: "#fff",
        border: "1px solid #1f2937",
        boxShadow: "0 8px 22px rgba(0,0,0,.35)",
        zIndex: 50,
        pointerEvents: "none", // never blocks clicks/log scrolling
      }}
    >
      <div
        style={{
          width: 16,
          height: 16,
          border: "2px solid #64748b",
          borderTopColor: "#0ea5e9",
          borderRadius: "50%",
          animation: "spin .9s linear infinite",
        }}
      />
      <span>{message}</span>
      <style>{`@keyframes spin{to{transform:rotate(360deg)}}`}</style>
    </div>
  );
}
