"use client";

import { QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { ThemeProvider } from "@/components/providers/theme-provider";
import { createQueryClient } from "@/lib/api/query-client";
import { ApiMockProvider } from "@/mocks/provider";

export function Providers({ children }: { children: ReactNode }) {
  const [queryClient] = useState(createQueryClient);
  return (
    <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
      <QueryClientProvider client={queryClient}>
        <ApiMockProvider>{children}</ApiMockProvider>
      </QueryClientProvider>
    </ThemeProvider>
  );
}
