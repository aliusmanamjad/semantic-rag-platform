import { describe, expect, it } from "vitest";
import { conversationTitleSchema, questionSchema } from "./schemas";

describe("chat form schemas", () => {
  it("requires a non-empty question and trims whitespace", () => {
    expect(questionSchema.safeParse({ question: "   " }).success).toBe(false);
    expect(questionSchema.parse({ question: "  What is indexed?  " })).toEqual({
      question: "What is indexed?",
    });
  });

  it("limits conversation titles", () => {
    expect(conversationTitleSchema.safeParse({ title: "" }).success).toBe(false);
    expect(conversationTitleSchema.safeParse({ title: "x".repeat(121) }).success).toBe(false);
    expect(conversationTitleSchema.parse({ title: "  Onboarding  " })).toEqual({
      title: "Onboarding",
    });
  });
});
