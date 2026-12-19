"use client";

import { LogIn } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useSession } from "@/hooks/use-session";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { LogoutButton } from "./logout-button";

export function SessionStatus() {
  const { user, isPending } = useSession();
  const pathname = usePathname();
  const loginHref =
    pathname === "/" || pathname === "/login" || pathname === "/register"
      ? "/login"
      : `/login?next=${encodeURIComponent(pathname)}`;

  if (isPending) {
    return (
      <div className="flex items-center gap-2" role="status" aria-label="Checking session">
        <Skeleton className="h-4 w-28" aria-hidden="true" />
        <span className="sr-only">Checking session</span>
      </div>
    );
  }

  if (user === undefined) {
    return (
      <div className="flex items-center gap-2">
        <Button
          asChild
          size="sm"
          className="gap-1.5 rounded-full bg-linear-to-r from-brand to-brand-accent px-4 text-brand-foreground shadow-md shadow-brand/25 transition hover:brightness-110 hover:shadow-lg"
        >
          <Link href={loginHref}>
            <LogIn className="size-4" aria-hidden="true" />
            Login
          </Link>
        </Button>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-2">
      {user.role === "admin" && (
        <Button asChild size="sm" variant="ghost">
          <Link href="/admin">Admin console</Link>
        </Button>
      )}
      {user.role === "reviewer" && (
        <Button asChild size="sm" variant="ghost">
          <Link href="/reviewer">Review console</Link>
        </Button>
      )}
      <span className="hidden text-xs text-muted-foreground sm:inline">
        Signed in as {user.email}
      </span>
      <LogoutButton />
    </div>
  );
}
