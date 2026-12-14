import { Copy, FileText, Gauge, LayoutDashboard, MessageSquare, ScrollText } from "lucide-react";
import type { SidebarSection } from "@/components/layout/sidebar";

export const reviewerSections: SidebarSection[] = [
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
    ],
  },
  {
    title: "Review",
    items: [
      {
        href: "/reviewer",
        label: "Overview",
        icon: <Gauge className="size-4" aria-hidden="true" />,
      },
      {
        href: "/reviewer/documents",
        label: "Documents",
        icon: <FileText className="size-4" aria-hidden="true" />,
      },
      {
        href: "/reviewer/duplicates",
        label: "Duplicates",
        icon: <Copy className="size-4" aria-hidden="true" />,
      },
      {
        href: "/reviewer/audit",
        label: "Audit log",
        icon: <ScrollText className="size-4" aria-hidden="true" />,
      },
    ],
  },
];
