import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Card, CardContent, CardDescription, CardHeader } from "@/components/ui/card";
import { RegisterForm } from "@/features/auth/register-form";
import { registrationEnabled } from "@/lib/config";

export const metadata: Metadata = { title: "Create account — Semantic RAG Platform" };

export default function RegisterPage() {
  if (!registrationEnabled) notFound();

  return (
    <Card>
      <CardHeader>
        <h1 className="text-2xl font-semibold tracking-tight">Create account</h1>
        <CardDescription>Start with a workspace for your PDF knowledge bases.</CardDescription>
      </CardHeader>
      <CardContent>
        <RegisterForm />
      </CardContent>
    </Card>
  );
}
