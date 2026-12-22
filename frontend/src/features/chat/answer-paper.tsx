"use client";

import type { Source } from "@/lib/api/types";

interface Block {
  kind: "heading" | "paragraph" | "list";
  text?: string;
  items?: string[];
  ordered?: boolean;
}

const CITATION = /[ \t]?\[([0-9a-fA-F-]{36})\]/g;
const BULLET = /^[-*•]\s+/;
const NUMBERED_ITEM = /^\d+[.)]\s+/;
const MARKDOWN_HEADING = /^#{1,6}\s+/;

function collectCitations(text: string): string[] {
  const ids: string[] = [];
  for (const match of text.matchAll(new RegExp(CITATION.source, "g"))) {
    const id = match[1];
    if (id !== undefined && !ids.includes(id)) ids.push(id);
  }
  return ids;
}

function withReferenceNumbers(text: string, ids: string[]): string {
  return text.replace(CITATION, (_match, id: string) => {
    const index = ids.indexOf(id);
    return index >= 0 ? ` [${index + 1}]` : "";
  });
}

function parseBlocks(text: string): Block[] {
  const blocks: Block[] = [];
  let paragraph: string[] = [];
  let list: Block | null = null;

  const flushParagraph = () => {
    if (paragraph.length > 0) {
      blocks.push({ kind: "paragraph", text: paragraph.join(" ") });
      paragraph = [];
    }
  };
  const flushList = () => {
    if (list !== null) {
      blocks.push(list);
      list = null;
    }
  };

  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (line === "") {
      flushParagraph();
      flushList();
      continue;
    }
    if (MARKDOWN_HEADING.test(line)) {
      flushParagraph();
      flushList();
      blocks.push({ kind: "heading", text: line.replace(MARKDOWN_HEADING, "") });
      continue;
    }
    if (BULLET.test(line) || NUMBERED_ITEM.test(line)) {
      flushParagraph();
      const ordered = NUMBERED_ITEM.test(line);
      if (list === null || list.ordered !== ordered) {
        flushList();
        list = { kind: "list", items: [], ordered };
      }
      list.items?.push(line.replace(BULLET, "").replace(NUMBERED_ITEM, ""));
      continue;
    }
    flushList();
    if (line.endsWith(":") && line.length <= 90) {
      flushParagraph();
      blocks.push({ kind: "heading", text: line.replace(/:$/, "") });
      continue;
    }
    paragraph.push(line);
  }
  flushParagraph();
  flushList();
  return blocks;
}

export function AnswerPaper({ content, sources }: { content: string; sources: Source[] }) {
  const ids = collectCitations(content);
  const blocks = parseBlocks(withReferenceNumbers(content, ids));
  const references = ids.map((id, index) => {
    const source = sources.find((item) => item.chunk_id === id);
    return {
      number: index + 1,
      label: source ? `${source.document_name}, p. ${source.page}` : `Source ${id.slice(0, 8)}`,
    };
  });

  return (
    <article
      aria-label="Assistant answer"
      className="max-w-[75ch] font-serif text-[length:var(--chat-answer-size,0.95rem)] leading-7"
    >
      {blocks.map((block, index) =>
        block.kind === "heading" ? (
          <h3
            key={index}
            className="mt-4 mb-1 font-sans text-sm font-semibold tracking-wide text-foreground/80 uppercase first:mt-0"
          >
            {block.text}
          </h3>
        ) : block.kind === "list" ? (
          block.ordered ? (
            <ol key={index} className="my-2 list-decimal space-y-1 pl-5">
              {block.items?.map((item, itemIndex) => (
                <li key={itemIndex}>{item}</li>
              ))}
            </ol>
          ) : (
            <ul key={index} className="my-2 list-disc space-y-1 pl-5">
              {block.items?.map((item, itemIndex) => (
                <li key={itemIndex}>{item}</li>
              ))}
            </ul>
          )
        ) : (
          <p key={index} className="my-2">
            {block.text}
          </p>
        ),
      )}
      {references.length > 0 && (
        <section className="mt-4 border-t pt-2 font-sans" aria-label="References">
          <h4 className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">
            References
          </h4>
          <ol className="mt-1 space-y-0.5 text-xs text-muted-foreground">
            {references.map((reference) => (
              <li key={reference.number}>
                [{reference.number}] {reference.label}
              </li>
            ))}
          </ol>
        </section>
      )}
    </article>
  );
}
