"use client";

import { usePathname } from "next/navigation";
import { MobileNav } from "@/components/layout/mobile-nav";
import { Sidebar } from "@/components/layout/sidebar";
import { adminSections } from "./navigation";

function activeItem(pathname: string): string | undefined {
  const hrefs = adminSections.flatMap((section) => section.items.map((item) => item.href));
  const matches = hrefs.filter(
    (href) => pathname === href || (href.startsWith("/admin") && pathname.startsWith(href)),
  );
  return matches.sort((a, b) => b.length - a.length)[0];
}

export function AdminNav() {
  const pathname = usePathname();
  return (
    <Sidebar
      sections={adminSections}
      activeHref={activeItem(pathname)}
      title="Administration"
      itemGapClassName="gap-[25px]"
    />
  );
}

export function AdminMobileNav() {
  const pathname = usePathname();
  return <MobileNav sections={adminSections} activeHref={activeItem(pathname)} />;
}
