import type { Metadata } from "next";
import Link from "next/link";
import { PageHeader } from "@/components/layout/page-header";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata: Metadata = { title: "API info — Semantic RAG Platform" };

const curlExample = `curl -H "X-API-Key: <your-key>" \\
  "http://localhost:3000/api/v1/knowledge-bases"`;

export default function ApiInfoPage() {
  return (
    <>
      <PageHeader
        title="API integration"
        description="Use the platform contract from your own services. Authentication, base URL and the machine-readable contract are below."
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Base URL</CardTitle>
            <CardDescription>All endpoints are versioned under this prefix.</CardDescription>
          </CardHeader>
          <CardContent>
            <code className="block rounded-md bg-muted px-3 py-2 font-mono text-sm">/api/v1</code>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Authentication</CardTitle>
            <CardDescription>
              Send a key created on the API keys page in the <code>X-API-Key</code> header.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <pre className="overflow-x-auto rounded-md bg-muted px-3 py-2 font-mono text-xs">
              {curlExample}
            </pre>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>OpenAPI contract</CardTitle>
            <CardDescription>The generated client types come from this document.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <p>
              <Link className="underline underline-offset-4" href="/openapi.json">
                Download the OpenAPI JSON
              </Link>
            </p>
            <p className="text-muted-foreground">
              Interactive documentation is available at <code>/docs</code> only when the API runs in
              development mode.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Provider privacy notice</CardTitle>
            <CardDescription>NFR-PRV-04.</CardDescription>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground">
            Questions and retrieved context can be forwarded to the configured LLM provider,
            including cloud providers. Do not submit material that may not leave your environment.
          </CardContent>
        </Card>
      </div>
    </>
  );
}
