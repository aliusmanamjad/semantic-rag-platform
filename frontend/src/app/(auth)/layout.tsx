import { FileSearch, ShieldCheck, Sparkles } from "lucide-react";
import type { ReactNode } from "react";
import { ThemeToggle } from "@/components/layout/theme-toggle";

const highlights = [
  {
    icon: FileSearch,
    title: "Evidence first",
    body: "Answers are grounded in your documents, with page-level citations.",
  },
  {
    icon: ShieldCheck,
    title: "Safe by default",
    body: "No evidence means no guess: the assistant says so instead of inventing.",
  },
  {
    icon: Sparkles,
    title: "Private knowledge bases",
    body: "Role-based access keeps every document scoped to the right people.",
  },
] as const;

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[1.05fr_1fr]">
      <a
        href="#auth-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-primary focus:px-4 focus:py-2 focus:text-primary-foreground"
      >
        Skip to content
      </a>
      <aside className="relative hidden overflow-hidden bg-primary p-12 text-primary-foreground lg:flex lg:flex-col lg:justify-between">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-24 -top-24 size-72 rounded-full bg-primary-foreground/10 blur-3xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-32 -left-20 size-96 rounded-full bg-primary-foreground/10 blur-3xl"
        />
        <div className="relative">
          <div className="flex items-center gap-3">
            <span className="flex size-11 items-center justify-center rounded-xl bg-primary-foreground/10 ring-1 ring-primary-foreground/20">
              <Sparkles className="size-5" aria-hidden="true" />
            </span>
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-primary-foreground">
                Semantic RAG
              </p>
              <p className="text-lg font-semibold tracking-tight">Platform</p>
            </div>
          </div>
          <h2 className="mt-14 max-w-md text-4xl font-semibold leading-tight tracking-tight">
            Grounded answers from your documents.
          </h2>
          <p className="mt-4 max-w-md text-sm leading-relaxed text-primary-foreground">
            A private retrieval-augmented workspace for PDFs, chat and administration.
          </p>
          <ul className="mt-10 space-y-5">
            {highlights.map((highlight) => (
              <li key={highlight.title} className="flex gap-3">
                <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-lg bg-primary-foreground/10">
                  <highlight.icon className="size-4" aria-hidden="true" />
                </span>
                <div>
                  <p className="text-sm font-semibold">{highlight.title}</p>
                  <p className="max-w-sm text-sm text-primary-foreground">{highlight.body}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>
        <p className="relative text-xs text-primary-foreground">
          Role-based access · Citation-validated answers · No default credentials
        </p>
      </aside>
      <div className="flex min-h-screen flex-col">
        <header className="flex h-16 items-center justify-between gap-4 px-6">
          <span className="text-sm font-semibold tracking-tight lg:hidden">
            Semantic RAG Platform
          </span>
          <span className="hidden text-sm text-muted-foreground lg:block">
            Secure workspace access
          </span>
          <ThemeToggle />
        </header>
        <main
          id="auth-content"
          tabIndex={-1}
          className="flex flex-1 items-center justify-center px-6 py-10"
        >
          <div className="w-full max-w-md">{children}</div>
        </main>
        <footer className="px-6 py-6 text-center text-xs text-muted-foreground">
          Protected by role-based access. No default credentials.
        </footer>
      </div>
    </div>
  );
}
