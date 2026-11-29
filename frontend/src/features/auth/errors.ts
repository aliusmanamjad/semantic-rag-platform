import { ApiError } from "@/lib/api/client";

export type AuthAction = "login" | "register";

const genericMessages: Record<AuthAction, string> = {
  login: "Unable to sign in. Check your details and try again.",
  register: "Unable to create your account. Check your details and try again.",
};

export function authErrorMessage(error: unknown, action: AuthAction): string {
  if (error instanceof ApiError && error.status === 429) {
    return "Too many attempts. Please try again later.";
  }
  return genericMessages[action];
}
