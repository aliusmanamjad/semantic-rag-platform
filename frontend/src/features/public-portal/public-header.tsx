import Link from "next/link";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { Button } from "@/components/ui/button";
import { publicPortalLinks } from "./content";

interface Props {
  chatEnabled: boolean;
}

export function PublicHeader({ chatEnabled }: Props) {
  return (
    <header className="sticky top-0 z-40 border-b bg-card">
      <div className="mx-auto flex w-full max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">
        <Link href={publicPortalLinks.home} className="flex min-w-0 items-center gap-3">
          <span
            aria-hidden="true"
            className="grid size-10 shrink-0 place-items-center rounded-md bg-brand text-sm font-bold text-brand-foreground"
          >
            LDA
          </span>
          <span className="min-w-0">
            <span className="block truncate text-sm font-semibold">
              Lahore Development Authority
            </span>
            <span className="block truncate text-xs text-muted-foreground">Ask LDA assistant</span>
          </span>
        </Link>
        <nav aria-label="Public portal" className="flex flex-wrap items-center gap-2">
          <Button asChild size="sm" variant="ghost">
            <Link href={publicPortalLinks.home}>Home</Link>
          </Button>
          <Button asChild size="sm" variant="ghost">
            <Link href={publicPortalLinks.faqs}>FAQs</Link>
          </Button>
          <Button asChild size="sm" variant="ghost">
            <Link href={publicPortalLinks.privacy}>Privacy &amp; model notice</Link>
          </Button>
          {chatEnabled && (
            <Button asChild size="sm">
              <Link href={publicPortalLinks.chat}>Open assistant</Link>
            </Button>
          )}
          <Button asChild size="sm" variant="outline">
            <Link href={publicPortalLinks.signIn}>Sign in</Link>
          </Button>
          <ThemeToggle />
        </nav>
      </div>
    </header>
  );
}
