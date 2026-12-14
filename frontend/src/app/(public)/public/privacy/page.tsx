import type { Metadata } from "next";
import { PublicPrivacyNotice } from "@/features/public-portal/public-privacy-notice";

export const metadata: Metadata = {
  title: "Privacy and model provider notice — Ask LDA",
  description:
    "How the public Ask LDA assistant stores sessions, keeps questions in memory and uses a language model provider.",
};

export default function PublicPrivacyPage() {
  return <PublicPrivacyNotice />;
}
