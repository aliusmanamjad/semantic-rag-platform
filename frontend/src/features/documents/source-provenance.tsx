import { CalendarClock, Fingerprint, Globe2, Upload } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { DocumentProvenance } from "@/lib/api/types";

export function SourceProvenance({ provenance }: { provenance: DocumentProvenance }) {
  const isWeb = provenance.kind === "web";
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          {isWeb ? (
            <Globe2 className="size-4" aria-hidden="true" />
          ) : (
            <Upload className="size-4" aria-hidden="true" />
          )}
          Source provenance
        </CardTitle>
        <CardDescription>
          Where the immutable original came from and how it is identified.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4 text-sm">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={isWeb ? "secondary" : "outline"}>{isWeb ? "Website" : "Upload"}</Badge>
          <span className="font-medium">{provenance.original_filename}</span>
        </div>
        {provenance.source_url !== undefined && provenance.source_url !== null && (
          <div className="space-y-1">
            <p className="text-xs font-medium text-muted-foreground">Source URL</p>
            <a
              href={provenance.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="block break-all text-primary hover:underline"
            >
              {provenance.source_url}
            </a>
          </div>
        )}
        <dl className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-1">
            <dt className="flex items-center gap-1 text-xs font-medium text-muted-foreground">
              <Fingerprint className="size-3" aria-hidden="true" />
              SHA-256
            </dt>
            <dd className="break-all font-mono text-xs">{provenance.sha256 ?? "Not reported"}</dd>
          </div>
          <div className="space-y-1">
            <dt className="flex items-center gap-1 text-xs font-medium text-muted-foreground">
              <CalendarClock className="size-3" aria-hidden="true" />
              Discovered
            </dt>
            <dd>{new Date(provenance.discovered_at).toLocaleString()}</dd>
          </div>
        </dl>
      </CardContent>
    </Card>
  );
}
