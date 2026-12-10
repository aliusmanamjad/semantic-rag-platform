import {
  Code2,
  Copy,
  Database,
  FileText,
  Gauge,
  KeyRound,
  LayoutDashboard,
  MessageSquare,
  ScrollText,
  Users,
} from "lucide-react";
import type { SidebarSection } from "@/components/layout/sidebar";

export const adminSections: SidebarSection[] = [
  {
    title: "Workspace",
    items: [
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
      {
        href: "/api-info",
        label: "API info",
        icon: <Code2 className="size-4" aria-hidden="true" />,
      },
    ],
  },
  {
    title: "Library",
    items: [
      { href: "/admin", label: "Overview", icon: <Gauge className="size-4" aria-hidden="true" /> },
      {
        href: "/admin/knowledge-bases",
        label: "Knowledge bases",
        icon: <Database className="size-4" aria-hidden="true" />,
      },
      {
        href: "/admin/documents",
        label: "Documents",
        icon: <FileText className="size-4" aria-hidden="true" />,
      },
      {
        href: "/admin/duplicates",
        label: "Duplicates",
        icon: <Copy className="size-4" aria-hidden="true" />,
      },
    ],
  },
  {
    title: "Administration",
    items: [
      {
        href: "/admin/users",
        label: "Users",
        icon: <Users className="size-4" aria-hidden="true" />,
      },
      {
        href: "/admin/audit",
        label: "Audit log",
        icon: <ScrollText className="size-4" aria-hidden="true" />,
      },
      {
        href: "/admin/api-keys",
        label: "API keys",
        icon: <KeyRound className="size-4" aria-hidden="true" />,
      },
    ],
  },
];
