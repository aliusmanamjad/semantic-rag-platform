"use client";

import { Code2, LayoutDashboard, MessageSquare, MessageSquareText } from "lucide-react";
import { usePathname } from "next/navigation";
import { publicChatEnabled } from "@/lib/config";
import { MobileNav } from "./mobile-nav";
import { Sidebar, type SidebarItem } from "./sidebar";

function items(): SidebarItem[] {
  const base: SidebarItem[] = [
    {
      href: "/dashboard",
      label: "Dashboard",
      icon: <LayoutDashboard className="size-4" aria-hidden="true" />,
    },
    {
      href: "/chat",
      label: "Chat",
      icon: <MessageSquare className="size-4" aria-hidden="true" />,
    },
    { href: "/api-info", label: "API info", icon: <Code2 className="size-4" aria-hidden="true" /> },
    { href: "/admin", label: "Admin" },
  ];
  if (publicChatEnabled) {
    base.push({
      href: "/public/chat",
      label: "Public chat",
      icon: <MessageSquareText className="size-4" aria-hidden="true" />,
    });
  }
  return base;
}

export function WorkspaceNav() {
  const pathname = usePathname();
  const sections = [{ items: items() }];
  return <Sidebar sections={sections} activeHref={pathname} title="Workspace" />;
}

export function WorkspaceMobileNav() {
  const pathname = usePathname();
  return <MobileNav sections={[{ items: items() }]} activeHref={pathname} />;
}
