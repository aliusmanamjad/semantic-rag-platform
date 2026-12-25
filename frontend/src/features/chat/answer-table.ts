const TABLE_CELL_SEPARATOR = /^:?-+:?$/;

export function splitTableRow(line: string): string[] {
  let text = line.trim();
  if (text.startsWith("|")) text = text.slice(1);
  if (text.endsWith("|") && !text.endsWith("\\|")) text = text.slice(0, -1);
  const cells: string[] = [];
  let current = "";
  for (let position = 0; position < text.length; position += 1) {
    const char = text.charAt(position);
    if (char === "\\" && text.charAt(position + 1) === "|") {
      current += "|";
      position += 1;
      continue;
    }
    if (char === "|") {
      cells.push(current.trim());
      current = "";
      continue;
    }
    current += char;
  }
  cells.push(current.trim());
  return cells;
}

export function isTableSeparator(line: string): boolean {
  if (!line.includes("|")) return false;
  const cells = splitTableRow(line);
  return cells.length > 0 && cells.every((cell) => TABLE_CELL_SEPARATOR.test(cell));
}
