import Link from "next/link";
import { MapPin } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export interface SidebarItem {
  href: string;
  label: string;
  icon?: ReactNode;
}

export interface SidebarSection {
  title?: string;
  items: SidebarItem[];
}

export interface SidebarProps {
  sections: SidebarSection[];
  activeHref?: string;
  title?: string;
  itemGapClassName?: string;
}

export function Sidebar({ sections, activeHref, title, itemGapClassName = "gap-1" }: SidebarProps) {
  return (
    <nav
      aria-label="Primary"
      className="sticky top-20 flex max-h-[calc(100vh-6rem)] min-h-[calc(100vh-6rem)] flex-col overflow-y-auto rounded-card border bg-card p-3"
    >
      {title !== undefined && (
        <p className="px-3 py-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
          {title}
        </p>
      )}
      <div className="flex flex-col gap-3">
        {sections.map((section, index) => (
          <div key={section.title ?? `section-${index}`}>
            {section.title !== undefined && (
              <p className="px-3 pb-1 text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
                {section.title}
              </p>
            )}
            <ul className={cn("flex flex-col", itemGapClassName)}>
              {section.items.map((item) => {
                const active = item.href === activeHref;
                return (
                  <li key={item.href}>
                    <Link
                      href={item.href}
                      aria-current={active ? "page" : undefined}
                      className={cn(
                        "flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors hover:bg-muted",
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
      </div>
      <div className="mt-auto space-y-1.5 border-t pt-4 text-xs text-muted-foreground">
        <p className="flex items-center gap-2 font-medium text-foreground">
          <MapPin className="size-4 shrink-0" aria-hidden="true" />
          Johar Town Office
        </p>
        <p>467-DII Johar Town, Lahore, Pakistan</p>
        <p>Office: Mon–Fri 9:00 AM – 5:00 PM</p>
        <p>One Window Cell: 9:00 AM – 6:00 PM</p>
      </div>
    </nav>
  );
}
