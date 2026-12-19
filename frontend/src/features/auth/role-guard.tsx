"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { LoadingState } from "@/components/layout/states";
import { useSession } from "@/hooks/use-session";
import type { User } from "@/lib/api/types";
import { landingFor } from "./redirect";

type Role = User["role"];

interface Props {
  allow: readonly Role[];
  children: ReactNode;
}

/**
 * UX-only route guard. The backend re-authorizes every request, so hiding a
 * page never grants or denies access on its own.
 */
export function RoleGuard({ allow, children }: Props) {
  const { user, isPending } = useSession();
  const router = useRouter();
  const pathname = usePathname();
  const allowed = user !== undefined && allow.includes(user.role);

  useEffect(() => {
    if (isPending || allowed) return;
    if (user === undefined) {
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
      return;
    }
    router.replace(landingFor(user.role));
  }, [allowed, isPending, pathname, router, user]);

  if (isPending) return <LoadingState label="Checking access…" />;
  if (!allowed) return <LoadingState label="Redirecting…" />;
  return <>{children}</>;
}
