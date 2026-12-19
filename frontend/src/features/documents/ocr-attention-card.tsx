import { ScanText } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { PageExtraction } from "@/lib/api/types";
import { ExtractionTable } from "./document-detail-sections";

const attentionClasses: ReadonlySet<PageExtraction["class"]> = new Set([
  "OCR_REQUIRED",
  "UNCERTAIN",
]);

export function OcrAttentionCard({ pages }: { pages: PageExtraction[] }) {
  const flagged = pages.filter((page) => attentionClasses.has(page.class));
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          <ScanText className="size-4" aria-hidden="true" />
          OCR attention
          {flagged.length > 0 && <Badge variant="warning">{flagged.length}</Badge>}
        </CardTitle>
        <CardDescription>
          Pages classified as OCR required or uncertain. OCR runs automatically for them in the OCR
          step; retry a failed OCR job or reprocess the version to run it again.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {flagged.length === 0 ? (
          <p className="text-sm text-muted-foreground">No pages need OCR.</p>
        ) : (
          <div className="space-y-3">
            <p className="text-sm text-muted-foreground">
              Page{flagged.length === 1 ? "" : "s"} {flagged.map((page) => page.page_no).join(", ")}{" "}
              of {pages.length}
            </p>
            <ExtractionTable pages={flagged} />
          </div>
        )}
      </CardContent>
    </Card>
  );
}
