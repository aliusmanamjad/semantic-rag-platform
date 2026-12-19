import { BookOpen, Bot, Landmark, MessageSquareText, ShieldCheck, Users } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { AppShell } from "@/components/layout/app-shell";
import { Sidebar, type SidebarItem } from "@/components/layout/sidebar";
import { Topbar } from "@/components/layout/topbar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { AnonymousOnly } from "@/features/auth/anonymous-only";
import { SessionStatus } from "@/features/auth/session-status";
import { publicChatEnabled } from "@/lib/config";

const ldaServices = [
  "Urban planning and development for Lahore, from land use to infrastructure",
  "Approved, regular and illegal housing schemes, with scheme status checks",
  "Building plan approval, building and zoning regulations",
  "One Window application status, sifting status and LDA City status",
  "Plot allocation, ballot results and lists of eligible applicants",
  "The Lahore Master Plan, public notices, tenders, auctions and downloads",
  "LDA schools, RTI requests, authority meetings and the resource center",
];

const assistantRoles = [
  "The general public can ask questions about LDA rules, schemes, notices and services and get plain-language answers with sources.",
  "LDA's internal teams get a document workspace for ingestion, duplicate and OCR review, and audited administration.",
  "Every answer is grounded in retrieved documents: when no evidence is found, the assistant says so instead of guessing.",
];

const leadership = [
  {
    name: "Maryam Nawaz Sharif",
    role: "Chairperson, LDA",
    image: "/lda/cm-portrait.webp",
    statement:
      "As Chairperson of LDA, I am committed to advancing sustainable urban development, improving infrastructure, and ensuring efficient service delivery for the people of Punjab. Together, we will transform our cities into modern, vibrant, and inclusive communities.",
    quote: true,
  },
  {
    name: "Ft. Lt. (R) Tahir Farooq",
    role: "Director General, LDA",
    image: "/lda/dg-avatar.jpg",
    statement:
      "Leads the Authority's administration as Lahore moves toward a world-class city: planning-led development, transparent approvals and services that reach citizens directly. The AI assistant is part of that direction - opening LDA's published material to the public and giving LDA's own teams a faster, audited way to work.",
    quote: false,
  },
];

export default function Home() {
  const items: SidebarItem[] = [
    { href: "/", label: "Overview", icon: <BookOpen className="size-4" aria-hidden="true" /> },
  ];
  if (publicChatEnabled) {
    items.push({
      href: "/public/chat",
      label: "Public chat",
      icon: <MessageSquareText className="size-4" aria-hidden="true" />,
    });
  }

  return (
    <AnonymousOnly>
      <AppShell
        topbar={
          <Topbar>
            <SessionStatus />
          </Topbar>
        }
        sidebar={<Sidebar sections={[{ items }]} activeHref="/" />}
        footer={
          <footer className="border-t bg-card">
            <div className="mx-auto flex w-full max-w-7xl items-center justify-center px-4 py-4 sm:px-6 lg:px-8">
              <p className="text-center text-xs font-semibold uppercase tracking-[0.2em] text-muted-foreground">
                An initiative by One Window Operations, LDA
              </p>
            </div>
          </footer>
        }
      >
        <h1 className="sr-only">Lahore Development Authority AI Assistant</h1>
        <div className="space-y-6">
          <section aria-labelledby="leadership-heading" className="space-y-4">
            <div>
              <h2 id="leadership-heading" className="text-lg font-semibold">
                Leadership
              </h2>
              <p className="text-sm text-muted-foreground">
                The people steering LDA&apos;s mission.
              </p>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              {leadership.map((person) => (
                <Card key={person.name}>
                  <CardContent className="flex flex-col items-center gap-4 pt-6 text-center">
                    <Image
                      src={person.image}
                      alt={`Portrait of ${person.name}`}
                      width={128}
                      height={128}
                      className="size-32 rounded-full border-4 border-brand/20 object-cover"
                    />
                    <div>
                      <p className="font-semibold">{person.name}</p>
                      <p className="text-xs text-muted-foreground">{person.role}</p>
                    </div>
                    {person.quote ? (
                      <blockquote className="text-sm leading-relaxed text-muted-foreground">
                        &ldquo;{person.statement}&rdquo;
                      </blockquote>
                    ) : (
                      <p className="text-sm leading-relaxed text-muted-foreground">
                        {person.statement}
                      </p>
                    )}
                  </CardContent>
                </Card>
              ))}
            </div>
          </section>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Bot className="size-5" aria-hidden="true" />
                Purpose
              </CardTitle>
              <CardDescription>
                Bringing AI-assisted, evidence-backed answers to Lahore Development Authority.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-sm leading-relaxed text-muted-foreground">
              <p>
                This project is LDA&apos;s first AI-assisted assistant: a generative,
                retrieval-augmented chatbot built on a semantic search platform that reads
                LDA&apos;s own documents and answers from them. Lahore Development Authority is
                responsible for planning and developing Lahore into a world-class city, and its work
                spans housing schemes, building approvals, the Master Plan, public notices and
                citizen services. Bringing AI into that environment is an innovation for the
                Authority: it moves routine questions from paper trails and queues to a
                conversational assistant that cites the page it answered from.
              </p>
              <p>
                For the general public, this is public facilitation reaching a new horizon. A
                citizen can ask about a building rule, a scheme&apos;s status, a notice or an
                application process at any time and receive an answer in plain language, with
                references to the source documents instead of a guess. Questions that would
                otherwise need a visit, a phone call or reading through long PDFs become a short
                conversation, and answers stay tied to LDA&apos;s published material.
              </p>
              <p>
                Inside LDA, the same engine powers an internal environment: administrators and
                reviewers ingest documents through a controlled pipeline, resolve duplicate or
                OCR-suspect files, and keep every lifecycle action audited. The public assistant and
                the internal workspace share one retrieval core, so improvements in document quality
                reach both audiences without duplicating effort.
              </p>
            </CardContent>
          </Card>

          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Landmark className="size-5" aria-hidden="true" />
                  What LDA does
                </CardTitle>
                <CardDescription>
                  The Authority&apos;s scope, as reflected on lda.gop.pk.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ul className="list-disc space-y-2 pl-5 text-sm text-muted-foreground">
                  {ldaServices.map((service) => (
                    <li key={service}>{service}</li>
                  ))}
                </ul>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Users className="size-5" aria-hidden="true" />
                  Who this assistant serves
                </CardTitle>
                <CardDescription>One platform, two audiences.</CardDescription>
              </CardHeader>
              <CardContent>
                <ul className="space-y-3 text-sm text-muted-foreground">
                  {assistantRoles.map((role) => (
                    <li key={role} className="flex gap-2">
                      <ShieldCheck
                        className="mt-0.5 size-4 shrink-0 text-primary"
                        aria-hidden="true"
                      />
                      {role}
                    </li>
                  ))}
                </ul>
                <div className="mt-4 flex flex-wrap items-center gap-2">
                  <Badge variant="secondary">Public portal</Badge>
                  <Badge variant="outline">Internal workspace</Badge>
                  {publicChatEnabled && (
                    <Button asChild variant="outline" size="sm">
                      <Link href="/public/privacy">Privacy notice</Link>
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </AppShell>
    </AnonymousOnly>
  );
}
