import type { User } from "@/lib/api/types";

export function safeNextPath(value: string | null): string {
  if (value === null || !value.startsWith("/") || value.startsWith("//")) return "/";
  return value;
}

/** Where each role lands after sign-in when no explicit `next` path is given. */
export function landingFor(role: User["role"]): string {
  if (role === "admin") return "/admin";
  if (role === "reviewer") return "/reviewer";
  return "/dashboard";
}
