import type { NextConfig } from "next";

// Local development default; override in frontend/.env.local or Docker Compose.
const backendInternalUrl = (process.env.BACKEND_INTERNAL_URL ?? "http://127.0.0.1:8000").replace(
  /\/$/,
  "",
);

const nextConfig: NextConfig = {
  // The floating dev indicator ("N") is Next.js tooling, not part of the product UI.
  devIndicators: false,
  experimental: {
    // Rewrites proxy POST /api/* to FastAPI; the default 30s cap would cut off
    // real LLM answers before the backend timeout (180s) can complete.
    proxyTimeout: 180_000,
  },
  // Playwright drives the dev server via 127.0.0.1; Next 16 blocks that origin's
  // HMR client by default, which prevents hydration (see allowedDevOrigins docs).
  allowedDevOrigins: ["127.0.0.1"],
  turbopack: {
    resolveAlias: {
      // MSW declares `node: null` for its browser entry; Next pre-renders client
      // components on the server, so alias only the browser build to the real file.
      "msw/browser": "./node_modules/msw/lib/browser/index.js",
    },
  },
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${backendInternalUrl}/api/:path*` },
      { source: "/openapi.json", destination: `${backendInternalUrl}/openapi.json` },
      { source: "/health", destination: `${backendInternalUrl}/health` },
      { source: "/ready", destination: `${backendInternalUrl}/ready` },
    ];
  },
};

export default nextConfig;
