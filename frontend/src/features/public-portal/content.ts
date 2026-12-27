export interface CorpusTopic {
  title: string;
  description: string;
  examples: readonly string[];
}

export interface CorpusStat {
  label: string;
  value: string;
  detail: string;
}

/**
 * Curated description of the captured public LDA corpus (D-072/D-073).
 * Only content ingested into a public knowledge base can be retrieved; the
 * numbers below describe the capture, not a live database count.
 */
export const corpusStats: readonly CorpusStat[] = [
  { label: "Site pages", value: "30", detail: "Rendered public pages captured" },
  { label: "Downloads", value: "39", detail: "PDF forms, notices and tenders" },
  { label: "One Window forms", value: "34", detail: "OWC application documents" },
];

export const corpusTopics: readonly CorpusTopic[] = [
  {
    title: "One Window application forms",
    description:
      "The 34 One Window application forms and the documents applicants must attach to a submission.",
    examples: [
      "Which documents are required for a One Window application?",
      "Where can I download the One Window application forms?",
    ],
  },
  {
    title: "Building and zoning rules",
    description:
      "Building and Zoning Regulations 2019: heights, setbacks, parking and approval requirements.",
    examples: [
      "What is the maximum building height for a commercial plot?",
      "What parking space is required for a residential building?",
    ],
  },
  {
    title: "Lahore Master Plan and land use",
    description:
      "Master plan material on residential, commercial and industrial zones and scheme approval.",
    examples: [
      "What does the Master Plan say about residential zones?",
      "How can I check whether a housing scheme is approved?",
    ],
  },
  {
    title: "Public notices, tenders and downloads",
    description:
      "Published notices, authority meeting documents, tender advertisements and downloadable reports.",
    examples: [
      "Which tender documents are currently available for download?",
      "What public notices have been published?",
    ],
  },
];

export const suggestedQuestions: readonly string[] = [
  "Which documents are required for a One Window application?",
  "What is the maximum building height for a commercial plot?",
  "How can I check whether a housing scheme is approved?",
];

export const publicPortalLinks = {
  lda: "https://lda.gop.pk",
  privacy: "/public/privacy",
  chat: "/public/chat",
  faqs: "/public/faqs",
  home: "/public",
  signIn: "/login",
} as const;
