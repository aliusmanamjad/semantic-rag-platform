import type { ReactNode } from "react";
import { ThemeToggle } from "@/components/layout/theme-toggle";

export function Topbar({ children }: { children?: ReactNode }) {
  return (
    <header className="sticky top-0 z-40 border-b bg-card">
      <div className="mx-auto flex h-16 w-full max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
        <div className="min-w-0">
          <span className="block truncate text-base font-semibold tracking-tight">
            Semantic RAG Platform
          </span>
          <span className="block truncate text-xs text-muted-foreground">
            Grounded answers from your PDFs
          </span>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {children}
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}
