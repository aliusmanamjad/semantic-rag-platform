import type { Metadata } from "next";
import { Suspense } from "react";
import { LoadingState } from "@/components/layout/states";
import { LoginForm } from "@/features/auth/login-form";
import { registrationEnabled } from "@/lib/config";

export const metadata: Metadata = { title: "Sign in — Semantic RAG Platform" };

export default function LoginPage() {
  return (
    <div className="space-y-8">
      <div className="space-y-2">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-primary">
          Welcome back
        </p>
        <h1 className="text-3xl font-semibold tracking-tight">Sign in</h1>
        <p className="text-sm text-muted-foreground">
          Access your knowledge bases and grounded chat.
        </p>
      </div>
      <Suspense fallback={<LoadingState label="Preparing sign in…" />}>
        <LoginForm registrationEnabled={registrationEnabled} />
      </Suspense>
    </div>
  );
}
