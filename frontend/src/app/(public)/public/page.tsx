import type { Metadata } from "next";
import { PublicPortalLanding } from "@/features/public-portal/public-portal-landing";
import { publicChatEnabled } from "@/lib/config";

export const metadata: Metadata = {
  title: "Ask LDA — public assistant",
  description:
    "Grounded answers from the public Lahore Development Authority corpus: One Window forms, building rules, Master Plan and notices.",
};

export default function PublicPortalPage() {
  return <PublicPortalLanding chatEnabled={publicChatEnabled} />;
}
