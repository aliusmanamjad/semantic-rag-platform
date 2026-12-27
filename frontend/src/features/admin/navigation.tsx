import {
  Brain,
  Copy,
  Database,
  FileText,
  Home,
  KeyRound,
  MessageSquare,
  ScrollText,
  Settings,
  Users,
} from "lucide-react";
import type { SidebarSection } from "@/components/layout/sidebar";

export const adminSections: SidebarSection[] = [
  {
    items: [
      { href: "/admin", label: "Home", icon: <Home className="size-4" aria-hidden="true" /> },
    ],
  },
  {
    title: "Assistant",
    items: [
      {
        href: "/chat",
        label: "Chat",
        icon: <MessageSquare className="size-4" aria-hidden="true" />,
      },
    ],
  },
  {
    title: "Library",
    items: [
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
      {
        href: "/admin/embedding-chunk-config",
        label: "Embedding & chunk config",
        icon: <Settings className="size-4" aria-hidden="true" />,
      },
      {
        href: "/admin/llm",
        label: "LLM models",
        icon: <Brain className="size-4" aria-hidden="true" />,
      },
      {
        href: "/admin/uat-feedback",
        label: "UAT feedback",
        icon: <MessageSquare className="size-4" aria-hidden="true" />,
      },
    ],
  },
];
