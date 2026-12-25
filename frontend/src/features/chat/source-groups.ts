import type { Source } from "@/lib/api/types";

export interface SourceGroup {
  documentName: string;
  pages: number[];
}

export function groupSources(sources: Source[]): SourceGroup[] {
  const grouped = new Map<string, Set<number>>();
  for (const source of sources) {
    const documentName =
      source.document_name.trim() === "" ? "Untitled document" : source.document_name;
    const pages = grouped.get(documentName) ?? new Set<number>();
    pages.add(source.page);
    grouped.set(documentName, pages);
  }
  return [...grouped.entries()].map(([documentName, pages]) => ({
    documentName,
    pages: [...pages].sort((left, right) => left - right),
  }));
}

export function sourceAriaLabel(group: SourceGroup): string {
  if (group.pages.length === 1) {
    return `Source: ${group.documentName}, page ${group.pages[0] ?? ""}`;
  }
  return `Source: ${group.documentName}, pages ${group.pages.join(", ")}`;
}

export function pagesLabel(pages: number[]): string {
  if (pages.length === 0) return "";
  return `${pages.length === 1 ? "p." : "pp."} ${pages.join(", ")}`;
}
