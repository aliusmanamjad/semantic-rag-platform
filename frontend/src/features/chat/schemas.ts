import { z } from "zod";

export const questionSchema = z.object({
  question: z.string().trim().min(1, "Enter a question"),
});

export const conversationTitleSchema = z.object({
  title: z.string().trim().min(1, "Enter a title").max(120, "Use at most 120 characters"),
});

export type QuestionValues = z.infer<typeof questionSchema>;
export type ConversationTitleValues = z.infer<typeof conversationTitleSchema>;
