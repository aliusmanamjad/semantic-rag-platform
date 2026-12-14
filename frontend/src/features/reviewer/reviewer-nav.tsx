"use client";

import { usePathname } from "next/navigation";
import { MobileNav } from "@/components/layout/mobile-nav";
import { Sidebar } from "@/components/layout/sidebar";
import { reviewerSections } from "./navigation";

function activeItem(pathname: string): string | undefined {
  const hrefs = reviewerSections.flatMap((section) => section.items.map((item) => item.href));
  const matches = hrefs.filter(
    (href) => pathname === href || (href.startsWith("/reviewer") && pathname.startsWith(href)),
  );
  return matches.sort((a, b) => b.length - a.length)[0];
}

export function ReviewerNav() {
  const pathname = usePathname();
  return <Sidebar sections={reviewerSections} activeHref={activeItem(pathname)} title="Review" />;
}

export function ReviewerMobileNav() {
  const pathname = usePathname();
  return <MobileNav sections={reviewerSections} activeHref={activeItem(pathname)} />;
}
