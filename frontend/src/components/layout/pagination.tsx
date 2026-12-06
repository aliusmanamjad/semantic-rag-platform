"use client";

import { Button } from "@/components/ui/button";

interface Props {
  total: number;
  offset: number;
  limit: number;
  noun: string;
  onOffsetChange: (offset: number) => void;
}

export function Pagination({ total, offset, limit, noun, onOffsetChange }: Props) {
  const hasPrevious = offset > 0;
  const hasNext = offset + limit < total;
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-muted-foreground">
      <span>
        {total} {noun}
        {total === 1 ? "" : "s"}
      </span>
      <div className="flex gap-2">
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={!hasPrevious}
          onClick={() => onOffsetChange(Math.max(0, offset - limit))}
        >
          Previous
        </Button>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={!hasNext}
          onClick={() => onOffsetChange(offset + limit)}
        >
          Next
        </Button>
      </div>
    </div>
  );
}
