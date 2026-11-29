import { apiFetch } from "@/lib/api/client";
import { userSchema } from "@/lib/api/schemas";
import type { ApiSchemas, User } from "@/lib/api/types";

export type LoginValues = ApiSchemas["LoginRequest"];
export type RegisterValues = ApiSchemas["RegisterRequest"];

export function login(values: LoginValues): Promise<User> {
  return apiFetch<User>("/api/v1/auth/login", {
    method: "POST",
    body: values,
    schema: userSchema,
  });
}

export function register(values: RegisterValues): Promise<User> {
  return apiFetch<User>("/api/v1/auth/register", {
    method: "POST",
    body: values,
    schema: userSchema,
  });
}

export function logout(): Promise<void> {
  return apiFetch<void>("/api/v1/auth/logout", { method: "POST" });
}
