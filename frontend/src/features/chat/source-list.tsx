import type { Source } from "@/lib/api/types";
import { groupSources, pagesLabel, sourceAriaLabel } from "./source-groups";

export function SourceList({ sources }: { sources: Source[] }) {
  const groups = groupSources(sources);
  if (groups.length === 0) return null;

  return (
    <section className="mt-4 border-t border-border pt-2.5 font-sans" aria-label="Answer sources">
      <h4 className="text-xs font-semibold text-muted-foreground">Sources</h4>
      <ul
        aria-label="Sources"
        className="mt-1 list-disc space-y-1 pl-4 text-xs text-muted-foreground marker:text-muted-foreground/70"
      >
        {groups.map((group) => (
          <li key={group.documentName}>
            <span aria-label={sourceAriaLabel(group)}>
              <span className="font-medium text-foreground/80">{group.documentName}</span>
              {group.pages.length > 0 && <span> — {pagesLabel(group.pages)}</span>}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
