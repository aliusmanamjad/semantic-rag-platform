"use client";

import {
  ClipboardCheck,
  Code2,
  LayoutDashboard,
  MessageSquare,
  MessageSquareText,
  ShieldCheck,
} from "lucide-react";
import { usePathname } from "next/navigation";
import { useSession } from "@/hooks/use-session";
import { publicChatEnabled } from "@/lib/config";
import type { User } from "@/lib/api/types";
import { MobileNav } from "./mobile-nav";
import { Sidebar, type SidebarItem } from "./sidebar";

function items(role: User["role"] | undefined): SidebarItem[] {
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
  ];
  if (role === "admin") {
    base.push({
      href: "/admin",
      label: "Admin",
      icon: <ShieldCheck className="size-4" aria-hidden="true" />,
    });
  }
  if (role === "reviewer") {
    base.push({
      href: "/reviewer",
      label: "Review",
      icon: <ClipboardCheck className="size-4" aria-hidden="true" />,
    });
  }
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
  const { user } = useSession();
  const sections = [{ items: items(user?.role) }];
  return <Sidebar sections={sections} activeHref={pathname} title="Workspace" />;
}

export function WorkspaceMobileNav() {
  const pathname = usePathname();
  const { user } = useSession();
  return <MobileNav sections={[{ items: items(user?.role) }]} activeHref={pathname} />;
}
