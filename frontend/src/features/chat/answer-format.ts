import { isTableSeparator, splitTableRow } from "./answer-table";

const CITATION = /[ \t]?(?:\[|［)[0-9a-fA-F-]{36}(?:\]|］)/g;
const FENCE = /^(```|~~~)\s*([a-zA-Z0-9_-]*)\s*$/;
const HEADING = /^(#{1,6})\s+(.+?)\s*#*\s*$/;
const LIST_ITEM = /^(\s*)([-*+•–]|\d+[.)])\s+(.*)$/;
const ORDERED_MARKER = /^\d+[.)]$/;
const HORIZONTAL_RULE = /^([-*_])(?:\s*\1){2,}$/;
const BAR_NUMBER = /^-?\d+(?:\.\d+)?/;

export interface ParagraphBlock {
  kind: "paragraph";
  text: string;
}

export interface HeadingBlock {
  kind: "heading";
  level: number;
  text: string;
}

export interface ListItem {
  text: string;
  children: ListBlock[];
}

export interface ListBlock {
  kind: "list";
  ordered: boolean;
  items: ListItem[];
}

export interface TableBlock {
  kind: "table";
  header: string[];
  rows: string[][];
}

export interface ChartItem {
  label: string;
  value: string;
  numeric: number | null;
}

export interface ChartBlock {
  kind: "chart";
  items: ChartItem[];
}

export interface FlowBlock {
  kind: "flow";
  steps: string[];
}

export interface CodeBlock {
  kind: "code";
  text: string;
}

export interface DividerBlock {
  kind: "divider";
}

export type AnswerBlock =
  | ParagraphBlock
  | HeadingBlock
  | ListBlock
  | TableBlock
  | ChartBlock
  | FlowBlock
  | CodeBlock
  | DividerBlock;

interface ListEntry {
  indent: number;
  ordered: boolean;
  text: string;
}

// Citations stay in the API payload for provenance; readers get clean prose.
export function stripCitations(text: string): string {
  return text
    .replace(CITATION, "")
    .replace(/[ \t]+$/gm, "")
    .trim();
}

function numericPrefix(value: string): number | null {
  const match = BAR_NUMBER.exec(value);
  if (match === null) return null;
  const parsed = Number.parseFloat(match[0]);
  return Number.isFinite(parsed) ? parsed : null;
}

function parseChart(lines: string[]): ChartItem[] {
  const items: ChartItem[] = [];
  for (const raw of lines) {
    const line = raw.trim();
    if (line === "") continue;
    const separator = line.indexOf(":");
    const label = (separator >= 0 ? line.slice(0, separator) : line).trim();
    const value = (separator >= 0 ? line.slice(separator + 1) : "").trim();
    if (label === "" && value === "") continue;
    const numeric = numericPrefix(value);
    if (label === "") {
      items.push({ label: value, value: "", numeric });
      continue;
    }
    items.push({ label, value, numeric });
  }
  return items;
}

function parseFlow(lines: string[]): string[] {
  const steps: string[] = [];
  for (const raw of lines) {
    for (const part of raw.split(/->|→/)) {
      const step = part.trim();
      if (step !== "") steps.push(step);
    }
  }
  return steps;
}

function parseFence(language: string, body: string[]): AnswerBlock[] {
  if (language === "chart") {
    const items = parseChart(body);
    return items.length > 0 ? [{ kind: "chart", items }] : [];
  }
  if (language === "flow") {
    const steps = parseFlow(body);
    return steps.length > 0 ? [{ kind: "flow", steps }] : [];
  }
  if (["", "md", "markdown", "text", "txt"].includes(language)) {
    return parseAnswer(body.join("\n"));
  }
  const text = body.join("\n").trimEnd();
  return text === "" ? [] : [{ kind: "code", text }];
}

function buildList(entries: ListEntry[], start: number, indent: number): [ListBlock, number] {
  const block: ListBlock = { kind: "list", ordered: entries[start]?.ordered ?? false, items: [] };
  let index = start;
  while (index < entries.length) {
    const entry = entries[index];
    if (entry === undefined || entry.indent < indent) break;
    if (entry.indent > indent) {
      const previous = block.items[block.items.length - 1];
      if (previous === undefined) break;
      const [child, next] = buildList(entries, index, entry.indent);
      previous.children.push(child);
      index = next;
      continue;
    }
    if (entry.ordered !== block.ordered) break;
    block.items.push({ text: entry.text, children: [] });
    index += 1;
  }
  return [block, index];
}

function buildListBlocks(entries: ListEntry[]): ListBlock[] {
  const blocks: ListBlock[] = [];
  let index = 0;
  while (index < entries.length) {
    const entry = entries[index];
    if (entry === undefined) break;
    const [block, next] = buildList(entries, index, entry.indent);
    blocks.push(block);
    if (next <= index) break;
    index = next;
  }
  return blocks;
}

export function parseAnswer(content: string): AnswerBlock[] {
  const lines = stripCitations(content).replace(/\r\n?/g, "\n").split("\n");
  const blocks: AnswerBlock[] = [];
  let paragraph: string[] = [];
  let listEntries: ListEntry[] = [];
  let index = 0;

  const flushParagraph = () => {
    if (paragraph.length === 0) return;
    blocks.push({ kind: "paragraph", text: paragraph.join(" ") });
    paragraph = [];
  };
  const flushList = () => {
    if (listEntries.length === 0) return;
    blocks.push(...buildListBlocks(listEntries));
    listEntries = [];
  };

  while (index < lines.length) {
    const raw = lines[index] ?? "";
    const trimmed = raw.trim();
    if (trimmed === "") {
      flushParagraph();
      flushList();
      index += 1;
      continue;
    }

    const fence = FENCE.exec(trimmed);
    if (fence !== null) {
      flushParagraph();
      flushList();
      const marker = fence[1] ?? "```";
      const language = (fence[2] ?? "").toLowerCase();
      const body: string[] = [];
      index += 1;
      while (index < lines.length && (lines[index] ?? "").trim() !== marker) {
        body.push(lines[index] ?? "");
        index += 1;
      }
      if (index < lines.length) index += 1;
      blocks.push(...parseFence(language, body));
      continue;
    }

    const heading = HEADING.exec(trimmed);
    if (heading !== null) {
      flushParagraph();
      flushList();
      blocks.push({
        kind: "heading",
        level: (heading[1] ?? "#").length,
        text: heading[2] ?? "",
      });
      index += 1;
      continue;
    }

    const nextLine = lines[index + 1];
    if (trimmed.includes("|") && nextLine !== undefined && isTableSeparator(nextLine)) {
      flushParagraph();
      flushList();
      const header = splitTableRow(trimmed);
      const rows: string[][] = [];
      index += 2;
      while (index < lines.length) {
        const candidate = (lines[index] ?? "").trim();
        if (candidate === "" || !candidate.includes("|") || isTableSeparator(candidate)) break;
        rows.push(splitTableRow(candidate));
        index += 1;
      }
      blocks.push({ kind: "table", header, rows });
      continue;
    }

    if (HORIZONTAL_RULE.test(trimmed)) {
      flushParagraph();
      flushList();
      blocks.push({ kind: "divider" });
      index += 1;
      continue;
    }

    const listMatch = LIST_ITEM.exec(raw);
    if (listMatch !== null) {
      flushParagraph();
      const indent = (listMatch[1] ?? "").replace(/\t/g, "  ").length;
      const marker = listMatch[2] ?? "-";
      const text = (listMatch[3] ?? "").trim();
      if (text !== "") {
        listEntries.push({ indent, ordered: ORDERED_MARKER.test(marker), text });
      }
      index += 1;
      continue;
    }

    if (listEntries.length > 0 && /^\s/.test(raw)) {
      const previous = listEntries[listEntries.length - 1];
      if (previous !== undefined) previous.text = `${previous.text} ${trimmed}`;
      index += 1;
      continue;
    }

    flushList();
    paragraph.push(trimmed);
    index += 1;
  }

  flushParagraph();
  flushList();
  return blocks;
}
