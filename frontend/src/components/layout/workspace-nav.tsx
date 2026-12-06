"use client";

import { LayoutDashboard, MessageSquare, MessageSquareText } from "lucide-react";
import { usePathname } from "next/navigation";
import { publicChatEnabled } from "@/lib/config";
import { Sidebar, type SidebarItem } from "./sidebar";

export function WorkspaceNav() {
  const pathname = usePathname();
  const items: SidebarItem[] = [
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
    { href: "/api-info", label: "API info" },
    { href: "/admin", label: "Admin" },
  ];
  if (publicChatEnabled) {
    items.push({
      href: "/public/chat",
      label: "Public chat",
      icon: <MessageSquareText className="size-4" aria-hidden="true" />,
    });
  }

  return <Sidebar items={items} activeHref={pathname} title="Workspace" />;
}
