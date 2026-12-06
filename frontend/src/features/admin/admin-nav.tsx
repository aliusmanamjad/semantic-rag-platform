"use client";

import { usePathname } from "next/navigation";
import { Sidebar, type SidebarItem } from "@/components/layout/sidebar";

const items: SidebarItem[] = [
  { href: "/dashboard", label: "Workspace" },
  { href: "/admin", label: "Overview" },
  { href: "/admin/knowledge-bases", label: "Knowledge bases" },
  { href: "/admin/documents", label: "Documents" },
  { href: "/admin/duplicates", label: "Duplicates" },
  { href: "/admin/users", label: "Users" },
  { href: "/admin/audit", label: "Audit log" },
  { href: "/admin/api-keys", label: "API keys" },
];

function activeItem(pathname: string): string | undefined {
  const candidates = items
    .map((item) => item.href)
    .filter((href) => href !== "/dashboard" && pathname.startsWith(href));
  return candidates.sort((a, b) => b.length - a.length)[0] ?? pathname;
}

export function AdminNav() {
  const pathname = usePathname();
  return <Sidebar items={items} activeHref={activeItem(pathname)} title="Administration" />;
}
