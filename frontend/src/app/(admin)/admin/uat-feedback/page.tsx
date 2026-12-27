import type { Metadata } from "next";
import { PageHeader } from "@/components/layout/page-header";
import { UatFeedbackPage } from "@/features/admin/uat-feedback-page";

export const metadata: Metadata = { title: "UAT Feedback ? Semantic RAG Platform" };

export default function UatFeedbackRoute() {
  return (
    <>
      <PageHeader
        title="UAT feedback"
        description="Temporary presentation view: registered UAT users, their questions, answers, verdicts, comments, and execution traces."
      />
      <UatFeedbackPage />
    </>
  );
}
