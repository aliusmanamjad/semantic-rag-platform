import type { AnswerBlock, ChartBlock, FlowBlock, ListBlock, TableBlock } from "./answer-format";
import { parseAnswer } from "./answer-format";

function Heading({ level, text }: { level: number; text: string }) {
  if (level <= 2) {
    return <h3 className="text-[1.1em] leading-snug font-semibold text-foreground">{text}</h3>;
  }
  return <h4 className="text-[1em] leading-snug font-semibold text-foreground">{text}</h4>;
}

function ListItems({ block }: { block: ListBlock }) {
  const items = block.items.map((item, index) => (
    <li key={index}>
      <span>{item.text}</span>
      {item.children.length > 0 && (
        <div className="mt-1 space-y-1">
          {item.children.map((child, childIndex) => (
            <ListItems key={childIndex} block={child} />
          ))}
        </div>
      )}
    </li>
  ));

  return block.ordered ? (
    <ol className="list-decimal space-y-1 pl-5 marker:text-muted-foreground">{items}</ol>
  ) : (
    <ul className="list-disc space-y-1 pl-5 marker:text-muted-foreground">{items}</ul>
  );
}

function Table({ block }: { block: TableBlock }) {
  const columnCount = Math.max(block.header.length, ...block.rows.map((row) => row.length));
  return (
    <div className="my-3 overflow-x-auto rounded-md border border-border">
      <table className="w-full border-collapse text-left text-[0.9em]">
        <thead className="bg-muted/60">
          <tr>
            {Array.from({ length: columnCount }, (_, cellIndex) => (
              <th
                key={cellIndex}
                scope="col"
                className="border-b border-border px-3 py-2 font-semibold text-foreground"
              >
                {block.header[cellIndex] ?? ""}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {block.rows.map((row, rowIndex) => (
            <tr key={rowIndex} className="border-b border-border last:border-b-0">
              {Array.from({ length: columnCount }, (_, cellIndex) => (
                <td key={cellIndex} className="px-3 py-1.5 align-top text-foreground/90">
                  {row[cellIndex] ?? ""}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function barWidth(itemValue: number | null, peak: number): string | null {
  if (itemValue === null || peak <= 0) return null;
  const raw = (Math.abs(itemValue) / peak) * 100;
  const percentage = Math.min(100, Math.max(raw > 0 ? 3 : 0, raw));
  return `${Number(percentage.toFixed(1))}%`;
}

function Chart({ block }: { block: ChartBlock }) {
  const peak = block.items.reduce(
    (highest, item) => Math.max(highest, item.numeric === null ? 0 : Math.abs(item.numeric)),
    0,
  );
  return (
    <figure
      aria-label="Chart"
      className="my-3 space-y-2.5 rounded-md border border-border bg-muted/30 p-3"
    >
      {block.items.map((item, index) => {
        const width = barWidth(item.numeric, peak);
        return (
          <div key={index} className="space-y-1">
            <div className="flex items-baseline justify-between gap-3 text-[0.9em]">
              <span className="font-medium text-foreground">{item.label}</span>
              {item.value !== "" && (
                <span className="shrink-0 text-muted-foreground tabular-nums">{item.value}</span>
              )}
            </div>
            {width !== null && (
              <div aria-hidden="true" className="h-2 overflow-hidden rounded-full bg-secondary">
                <div className="h-full rounded-full bg-primary" style={{ width }} />
              </div>
            )}
          </div>
        );
      })}
    </figure>
  );
}

function Flow({ block }: { block: FlowBlock }) {
  return (
    <figure aria-label="Flow" className="my-3 rounded-md border border-border bg-muted/30 p-3">
      <ol className="space-y-0">
        {block.steps.map((step, index) => (
          <li key={index} className="flex gap-3 pb-3 last:pb-0">
            <div className="flex flex-col items-center">
              <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">
                {index + 1}
              </span>
              {index < block.steps.length - 1 && (
                <span aria-hidden="true" className="my-1 w-px flex-1 bg-border" />
              )}
            </div>
            <p className="min-w-0 flex-1 pt-0.5 text-[0.9em] leading-relaxed text-foreground">
              {step}
            </p>
          </li>
        ))}
      </ol>
    </figure>
  );
}

function Block({ block }: { block: AnswerBlock }) {
  switch (block.kind) {
    case "heading":
      return <Heading level={block.level} text={block.text} />;
    case "list":
      return <ListItems block={block} />;
    case "table":
      return <Table block={block} />;
    case "chart":
      return <Chart block={block} />;
    case "flow":
      return <Flow block={block} />;
    case "code":
      return (
        <pre className="overflow-x-auto rounded-md bg-muted p-3 text-[0.85em]">
          <code>{block.text}</code>
        </pre>
      );
    case "divider":
      return <hr className="border-border" />;
    case "paragraph":
      return <p className="whitespace-pre-line">{block.text}</p>;
  }
}

export function AnswerContent({ content }: { content: string }) {
  const blocks = parseAnswer(content);
  if (blocks.length === 0) return null;

  return (
    <div
      aria-label="Assistant answer"
      className="space-y-3 font-sans text-[length:var(--chat-answer-size,0.95rem)] leading-relaxed break-words text-foreground"
    >
      {blocks.map((block, index) => (
        <Block key={index} block={block} />
      ))}
    </div>
  );
}
