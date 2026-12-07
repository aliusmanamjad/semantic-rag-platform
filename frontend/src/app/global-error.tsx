"use client";

import { useEffect } from "react";

// global-error replaces the root layout, so Tailwind tokens and next/font are
// not available here. Use self-contained inline styles (the one intentional
// exception to the design-token rule) and never log document text, tokens or PII.
export default function GlobalError({ error, retry }: { error: unknown; retry: () => void }) {
  useEffect(() => {
    // Structured client telemetry would go here; keep it free of sensitive data.
  }, [error]);

  return (
    <html lang="en">
      <body
        style={{
          alignItems: "center",
          backgroundColor: "#0b0c0f",
          color: "#fafafa",
          display: "flex",
          fontFamily: "system-ui, -apple-system, Segoe UI, sans-serif",
          justifyContent: "center",
          margin: 0,
          minHeight: "100vh",
          padding: "24px",
        }}
      >
        <main style={{ maxWidth: "26rem", textAlign: "center" }}>
          <h1 style={{ fontSize: "1.25rem", margin: "0 0 0.5rem" }}>Something went wrong</h1>
          <p
            style={{
              color: "#a1a1aa",
              fontSize: "0.875rem",
              lineHeight: 1.6,
              margin: "0 0 1.5rem",
            }}
          >
            The application failed to render. Try again, or reload the page if the problem
            continues.
          </p>
          <button
            type="button"
            onClick={retry}
            style={{
              backgroundColor: "#fafafa",
              border: "1px solid transparent",
              borderRadius: "0.375rem",
              color: "#0b0c0f",
              cursor: "pointer",
              fontSize: "0.875rem",
              fontWeight: 500,
              padding: "0.5rem 1rem",
            }}
          >
            Try again
          </button>
        </main>
      </body>
    </html>
  );
}
