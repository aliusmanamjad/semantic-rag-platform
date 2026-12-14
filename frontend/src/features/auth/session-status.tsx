"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useSession } from "@/hooks/use-session";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { registrationEnabled } from "@/lib/config";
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
        <Button asChild size="sm">
          <Link href={loginHref}>Sign in</Link>
        </Button>
        {registrationEnabled && (
          <Button asChild size="sm" variant="outline">
            <Link href="/register">Create account</Link>
          </Button>
        )}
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
