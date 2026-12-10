"use client";

import { Menu } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import type { SidebarSection } from "./sidebar";

export interface MobileNavProps {
  sections: SidebarSection[];
  activeHref?: string;
}

export function MobileNav({ sections, activeHref }: MobileNavProps) {
  const pathname = usePathname();
  return (
    // Re-mounting on navigation closes the disclosure after a link is followed.
    <details key={pathname} className="relative md:hidden">
      <summary className="flex cursor-pointer list-none items-center gap-2 rounded-md border px-3 py-2 text-sm font-medium transition-colors hover:bg-muted [&::-webkit-details-marker]:hidden">
        <Menu className="size-4" aria-hidden="true" />
        Menu
      </summary>
      <nav
        aria-label="Mobile"
        className="absolute right-0 top-11 z-50 w-72 max-w-[calc(100vw-2rem)] rounded-card border bg-popover p-3 text-popover-foreground shadow-lg"
      >
        {sections.map((section, index) => (
          <div key={section.title ?? `section-${index}`} className="py-1">
            {section.title !== undefined && (
              <p className="px-2 pb-1 text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
                {section.title}
              </p>
            )}
            <ul className="space-y-0.5">
              {section.items.map((item) => {
                const active = item.href === activeHref;
                return (
                  <li key={item.href}>
                    <Link
                      href={item.href}
                      aria-current={active ? "page" : undefined}
                      className={cn(
                        "flex items-center gap-3 rounded-md px-2 py-2 text-sm transition-colors hover:bg-muted",
                        active && "bg-accent font-medium text-accent-foreground",
                      )}
                    >
                      {item.icon}
                      <span>{item.label}</span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>
    </details>
  );
}
