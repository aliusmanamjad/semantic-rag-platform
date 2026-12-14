import Link from "next/link";
import { publicPortalLinks } from "./content";

export function PublicFooter() {
  return (
    <footer className="border-t bg-card">
      <div className="mx-auto flex w-full max-w-7xl flex-wrap items-center justify-between gap-x-6 gap-y-2 px-4 py-5 text-xs text-muted-foreground sm:px-6 lg:px-8">
        <p>Public answers use public knowledge bases only. Do not submit sensitive information.</p>
        <nav aria-label="Public footer" className="flex flex-wrap items-center gap-x-4 gap-y-1">
          <Link
            className="underline underline-offset-2 hover:text-foreground"
            href={publicPortalLinks.privacy}
          >
            Privacy &amp; model provider notice
          </Link>
          <a
            className="underline underline-offset-2 hover:text-foreground"
            href={publicPortalLinks.lda}
            rel="noreferrer"
            target="_blank"
          >
            lda.gop.pk (opens in a new tab)
          </a>
        </nav>
      </div>
    </footer>
  );
}
