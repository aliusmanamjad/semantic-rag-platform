import { FaqList } from "@/features/faq/faq-list";

export default function FaqPage() {
  return (
    <div className="mx-auto w-full max-w-3xl space-y-6">
      <section>
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
          Frequently asked questions
        </h1>
        <p className="text-sm text-muted-foreground">
          Questions asked three or more times, with the most recent answer from the assistant.
        </p>
      </section>
      <FaqList />
    </div>
  );
}
