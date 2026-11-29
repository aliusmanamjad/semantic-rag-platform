import { Badge } from "@/components/ui/badge";
import type { Source } from "@/lib/api/types";

export function SourceChips({ sources }: { sources: Source[] }) {
  if (sources.length === 0) return null;

  return (
    <ul className="flex flex-wrap gap-2" aria-label="Cited sources">
      {sources.map((source, index) => {
        const label = `${source.document_name}, page ${source.page}`;
        return (
          <li key={`${source.chunk_id}-${index}`}>
            <Badge variant="outline" aria-label={`Source: ${label}`} title={label}>
              {source.document_name} · p. {source.page}
            </Badge>
          </li>
        );
      })}
    </ul>
  );
}
