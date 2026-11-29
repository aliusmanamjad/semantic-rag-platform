import type { Metadata } from "next";
import { Suspense } from "react";
import { LoadingState } from "@/components/layout/states";
import { Card, CardContent, CardDescription, CardHeader } from "@/components/ui/card";
import { LoginForm } from "@/features/auth/login-form";
import { registrationEnabled } from "@/lib/config";

export const metadata: Metadata = { title: "Sign in — Semantic RAG Platform" };

export default function LoginPage() {
  return (
    <Card>
      <CardHeader>
        <h1 className="text-2xl font-semibold tracking-tight">Sign in</h1>
        <CardDescription>Access your knowledge bases and grounded chat.</CardDescription>
      </CardHeader>
      <CardContent>
        <Suspense fallback={<LoadingState label="Preparing sign in…" />}>
          <LoginForm registrationEnabled={registrationEnabled} />
        </Suspense>
      </CardContent>
    </Card>
  );
}
