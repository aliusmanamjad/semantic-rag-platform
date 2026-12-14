import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { useSession } from "@/hooks/use-session";
import { queryKeys } from "@/lib/api/query-keys";
import type { User } from "@/lib/api/types";
import { RoleGuard } from "./role-guard";

const replace = vi.fn();
vi.mock("next/navigation", () => ({
  usePathname: () => "/reviewer",
  useRouter: () => ({ replace }),
}));
vi.mock("@/hooks/use-session", () => ({ useSession: vi.fn() }));

const mockedUseSession = vi.mocked(useSession);
const reviewer: User = {
  id: "00000000-0000-4000-8000-000000000003",
  email: "reviewer@example.invalid",
  role: "reviewer",
  is_active: true,
  created_at: "2026-01-01T00:00:00Z",
};

function sessionState(user: User | undefined, isPending = false): ReturnType<typeof useSession> {
  return {
    user,
    isPending,
    isAuthenticated: user !== undefined,
    error: null,
    refresh: vi.fn(),
    invalidate: vi.fn(),
    queryKey: queryKeys.me,
  };
}

const guard = (
  <RoleGuard allow={["reviewer", "admin"]}>
    <p>Review workspace</p>
  </RoleGuard>
);

beforeEach(() => {
  replace.mockReset();
  mockedUseSession.mockReturnValue(sessionState(reviewer));
});

describe("RoleGuard", () => {
  it("renders the workspace for an allowed role", () => {
    render(guard);

    expect(screen.getByText("Review workspace")).toBeVisible();
    expect(replace).not.toHaveBeenCalled();
  });

  it("shows a pending state while the session is loading", () => {
    mockedUseSession.mockReturnValue(sessionState(undefined, true));
    render(guard);

    expect(screen.getByText("Checking access…")).toBeVisible();
    expect(replace).not.toHaveBeenCalled();
  });

  it("redirects an ordinary user to the user dashboard", () => {
    mockedUseSession.mockReturnValue(sessionState({ ...reviewer, role: "user" }));
    render(guard);

    expect(replace).toHaveBeenCalledWith("/dashboard");
    expect(screen.queryByText("Review workspace")).toBeNull();
  });

  it("redirects anonymous visitors to login with a return path", () => {
    mockedUseSession.mockReturnValue(sessionState(undefined));
    render(guard);

    expect(replace).toHaveBeenCalledWith("/login?next=%2Freviewer");
    expect(screen.queryByText("Review workspace")).toBeNull();
  });
});
