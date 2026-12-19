import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { useSession } from "@/hooks/use-session";
import { queryKeys } from "@/lib/api/query-keys";
import type { User } from "@/lib/api/types";
import { AnonymousOnly } from "./anonymous-only";

const replace = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace }),
}));
vi.mock("@/hooks/use-session", () => ({ useSession: vi.fn() }));

const mockedUseSession = vi.mocked(useSession);
const admin: User = {
  id: "00000000-0000-4000-8000-000000000001",
  email: "admin@example.invalid",
  role: "admin",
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

const guarded = (
  <AnonymousOnly>
    <p>Public overview</p>
  </AnonymousOnly>
);

beforeEach(() => {
  replace.mockReset();
});

describe("AnonymousOnly", () => {
  it("renders for anonymous visitors", () => {
    mockedUseSession.mockReturnValue(sessionState(undefined));
    render(guarded);

    expect(screen.getByText("Public overview")).toBeVisible();
    expect(replace).not.toHaveBeenCalled();
  });

  it("sends a signed-in admin to the admin dashboard", () => {
    mockedUseSession.mockReturnValue(sessionState(admin));
    render(guarded);

    expect(replace).toHaveBeenCalledWith("/admin");
    expect(screen.queryByText("Public overview")).toBeNull();
  });

  it("sends a signed-in reviewer to the review console", () => {
    mockedUseSession.mockReturnValue(sessionState({ ...admin, role: "reviewer" }));
    render(guarded);

    expect(replace).toHaveBeenCalledWith("/reviewer");
  });

  it("sends a signed-in user to the user dashboard", () => {
    mockedUseSession.mockReturnValue(sessionState({ ...admin, role: "user" }));
    render(guarded);

    expect(replace).toHaveBeenCalledWith("/dashboard");
  });

  it("renders nothing while the session is loading", () => {
    mockedUseSession.mockReturnValue(sessionState(undefined, true));
    render(guarded);

    expect(screen.queryByText("Public overview")).toBeNull();
    expect(replace).not.toHaveBeenCalled();
  });
});
