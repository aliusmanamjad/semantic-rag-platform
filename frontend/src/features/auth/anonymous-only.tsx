"use client";

import { useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { useSession } from "@/hooks/use-session";
import { landingFor } from "./redirect";

/**
 * UX-only guard for the public landing page: anonymous visitors see it, while
 * signed-in users are sent to their role's home. The backend still authorizes
 * every request, so this never grants or denies access on its own.
 */
export function AnonymousOnly({ children }: { children: ReactNode }) {
  const { user, isPending } = useSession();
  const router = useRouter();

  useEffect(() => {
    if (user !== undefined) router.replace(landingFor(user.role));
  }, [router, user]);

  if (isPending || user !== undefined) return null;
  return <>{children}</>;
}
