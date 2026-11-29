import { CircleAlert, Inbox, LoaderCircle } from "lucide-react";
import type { ReactNode } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export function LoadingState({ label = "Loading…" }: { label?: string }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="flex min-h-48 flex-col items-center justify-center gap-3 text-muted-foreground"
    >
      <LoaderCircle className="size-6 animate-spin" aria-hidden="true" />
      <p className="text-sm">{label}</p>
    </div>
  );
}

export interface EmptyStateProps {
  title: string;
  description: string;
  children?: ReactNode;
}

export function EmptyState({ title, description, children }: EmptyStateProps) {
  return (
    <Card>
      <CardHeader className="items-center text-center">
        <Inbox className="size-8 text-muted-foreground" aria-hidden="true" />
        <CardTitle>{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      {children !== undefined && (
        <CardContent className="flex justify-center">{children}</CardContent>
      )}
    </Card>
  );
}

export interface ErrorStateProps {
  title?: string;
  description: string;
  requestId?: string;
  children?: ReactNode;
}

export function ErrorState({
  title = "Something went wrong",
  description,
  requestId,
  children,
}: ErrorStateProps) {
  return (
    <Card role="alert">
      <CardHeader className="items-center text-center">
        <CircleAlert className="size-8 text-destructive" aria-hidden="true" />
        <CardTitle>{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
        {requestId !== undefined && (
          <p className="text-xs text-muted-foreground">Reference: {requestId}</p>
        )}
      </CardHeader>
      {children !== undefined && (
        <CardContent className="flex justify-center">{children}</CardContent>
      )}
    </Card>
  );
}
