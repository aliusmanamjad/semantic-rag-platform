"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { queryKeys } from "@/lib/api/query-keys";
import { authErrorMessage } from "./errors";
import { login } from "./api";
import { safeNextPath } from "./redirect";
import { loginSchema, type LoginFormValues } from "./schemas";

export function LoginForm({ registrationEnabled }: { registrationEnabled: boolean }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const queryClient = useQueryClient();
  const [formError, setFormError] = useState<string | null>(null);

  const form = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  });

  const mutation = useMutation({
    mutationFn: login,
    onSuccess: (user) => {
      queryClient.setQueryData(queryKeys.me, user);
      router.replace(safeNextPath(searchParams.get("next")));
    },
    onError: (error: unknown) => setFormError(authErrorMessage(error, "login")),
  });

  const onSubmit = form.handleSubmit((values) => {
    setFormError(null);
    mutation.mutate(values);
  });

  const emailError = form.formState.errors.email?.message;
  const passwordError = form.formState.errors.password?.message;

  return (
    <form className="space-y-4" onSubmit={onSubmit} noValidate>
      {formError !== null && (
        <p
          role="alert"
          className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
        >
          {formError}
        </p>
      )}
      <div className="space-y-2">
        <Label htmlFor="login-email">Email</Label>
        <Input
          id="login-email"
          type="email"
          autoComplete="email"
          aria-invalid={emailError !== undefined}
          aria-describedby={emailError !== undefined ? "login-email-error" : undefined}
          {...form.register("email")}
        />
        {emailError !== undefined && (
          <p id="login-email-error" role="alert" className="text-sm text-destructive">
            {emailError}
          </p>
        )}
      </div>
      <div className="space-y-2">
        <Label htmlFor="login-password">Password</Label>
        <Input
          id="login-password"
          type="password"
          autoComplete="current-password"
          aria-invalid={passwordError !== undefined}
          aria-describedby={passwordError !== undefined ? "login-password-error" : undefined}
          {...form.register("password")}
        />
        {passwordError !== undefined && (
          <p id="login-password-error" role="alert" className="text-sm text-destructive">
            {passwordError}
          </p>
        )}
      </div>
      <Button type="submit" className="w-full" disabled={mutation.isPending}>
        {mutation.isPending ? "Signing in…" : "Sign in"}
      </Button>
      {registrationEnabled && (
        <p className="text-center text-sm text-muted-foreground">
          Need an account?{" "}
          <Link
            href="/register"
            className="text-primary underline underline-offset-4 hover:opacity-80"
          >
            Create one
          </Link>
        </p>
      )}
    </form>
  );
}
