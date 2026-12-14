import { BookOpenCheck, Lock, MessagesSquare, Scale } from "lucide-react";
import Link from "next/link";
import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { corpusStats, corpusTopics, publicPortalLinks } from "./content";

const trustPoints = [
  {
    icon: BookOpenCheck,
    title: "Answers carry sources",
    description:
      "Every grounded answer cites the public document and page it came from, so you can check the statement yourself.",
  },
  {
    icon: Scale,
    title: "No guesswork",
    description:
      "When the public knowledge base has no matching evidence, the assistant says so instead of asking a model to invent an answer.",
  },
  {
    icon: Lock,
    title: "Public scope only",
    description:
      "Private and internal knowledge bases are filtered out before retrieval; public sessions never expose administration data.",
  },
] as const;

export function PublicPortalLanding({ chatEnabled }: { chatEnabled: boolean }) {
  return (
    <div className="space-y-10">
      <section aria-labelledby="public-hero-title" className="space-y-4">
        <PageHeader
          title="Ask LDA about public services"
          description="Grounded answers from the public Lahore Development Authority corpus: One Window forms, building rules, the Master Plan and published notices."
          actions={
            chatEnabled ? (
              <Button asChild>
                <Link href={publicPortalLinks.chat}>
                  <MessagesSquare className="size-4" aria-hidden="true" />
                  Open the assistant
                </Link>
              </Button>
            ) : undefined
          }
        />
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="secondary">Public assistant</Badge>
          <Badge variant="outline">No account needed</Badge>
          <Badge variant="outline">Public knowledge bases only</Badge>
        </div>
        {!chatEnabled && (
          <p
            role="status"
            className="rounded-card border bg-muted px-4 py-3 text-sm text-muted-foreground"
          >
            The public assistant is not enabled on this deployment yet. The corpus overview and
            privacy notice below remain available.
          </p>
        )}
        <dl className="grid gap-3 sm:grid-cols-3">
          {corpusStats.map((stat) => (
            <div key={stat.label} className="rounded-card border bg-card p-4">
              <dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                {stat.label}
              </dt>
              <dd className="mt-1 text-2xl font-semibold text-brand">{stat.value}</dd>
              <dd className="text-xs text-muted-foreground">{stat.detail}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section aria-labelledby="corpus-topics-title" className="space-y-4">
        <h2 id="corpus-topics-title" className="text-xl font-semibold tracking-tight">
          What you can ask about
        </h2>
        <p className="max-w-3xl text-sm text-muted-foreground">
          The captured corpus is ingested as ordinary public documents. Only sources indexed into
          the public knowledge base can be retrieved.
        </p>
        <div className="grid gap-4 md:grid-cols-2">
          {corpusTopics.map((topic) => (
            <Card key={topic.title}>
              <CardHeader>
                <CardTitle>{topic.title}</CardTitle>
                <CardDescription>{topic.description}</CardDescription>
              </CardHeader>
              <CardContent>
                <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                  Example questions
                </p>
                <ul className="mt-2 space-y-1 text-sm">
                  {topic.examples.map((example) => (
                    <li key={example} className="flex gap-2">
                      <span aria-hidden="true" className="text-brand-accent">
                        &bull;
                      </span>
                      <span>{example}</span>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      <section aria-labelledby="how-answers-work-title" className="space-y-4">
        <h2 id="how-answers-work-title" className="text-xl font-semibold tracking-tight">
          How answers work
        </h2>
        <div className="grid gap-4 sm:grid-cols-3">
          {trustPoints.map((point) => (
            <div key={point.title} className="rounded-card border bg-card p-4">
              <point.icon className="size-5 text-brand" aria-hidden="true" />
              <h3 className="mt-2 text-sm font-semibold">{point.title}</h3>
              <p className="mt-1 text-sm text-muted-foreground">{point.description}</p>
            </div>
          ))}
        </div>
      </section>

      <section aria-labelledby="privacy-summary-title">
        <Card>
          <CardHeader>
            <CardTitle id="privacy-summary-title">Privacy and the model provider</CardTitle>
            <CardDescription>
              Public sessions are temporary, and questions are kept in memory for the active session
              only.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-muted-foreground">
            <p>
              Answers are generated by a language model configured by the operator. The question and
              the retrieved public excerpts may be sent to that provider, which can be a cloud
              service or a model running on the operator&apos;s own infrastructure. Private
              knowledge bases are never used for public answers.
            </p>
            <p>
              Do not enter personal, confidential or sensitive information. The assistant is an
              information aid, not an official decision or legal advice.
            </p>
            <Button asChild variant="outline" size="sm">
              <Link href={publicPortalLinks.privacy}>Read the full notice</Link>
            </Button>
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
