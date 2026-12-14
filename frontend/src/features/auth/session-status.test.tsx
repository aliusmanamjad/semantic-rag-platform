import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { useSession } from "@/hooks/use-session";
import { queryKeys } from "@/lib/api/query-keys";
import type { User } from "@/lib/api/types";
import { SessionStatus } from "./session-status";

vi.mock("next/navigation", () => ({
  usePathname: () => "/chat",
  useRouter: () => ({ replace: vi.fn() }),
}));
vi.mock("@/lib/config", () => ({ registrationEnabled: true }));
vi.mock("@/hooks/use-session", () => ({ useSession: vi.fn() }));

const mockedUseSession = vi.mocked(useSession);
const adminUser: User = {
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

function renderStatus(): void {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  );
  render(<SessionStatus />, { wrapper });
}

beforeEach(() => {
  mockedUseSession.mockReturnValue(sessionState(undefined));
});

describe("SessionStatus", () => {
  it("offers sign-in and sign-up actions to anonymous visitors", () => {
    renderStatus();

    expect(screen.getByRole("link", { name: "Sign in" })).toHaveAttribute(
      "href",
      "/login?next=%2Fchat",
    );
    expect(screen.getByRole("link", { name: "Create account" })).toHaveAttribute(
      "href",
      "/register",
    );
    expect(screen.queryByText("Signed out")).toBeNull();
  });

  it("offers an admin console shortcut only to admins", () => {
    mockedUseSession.mockReturnValue(sessionState(adminUser));
    renderStatus();

    expect(screen.getByRole("link", { name: "Admin console" })).toHaveAttribute("href", "/admin");
    expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
  });

  it("offers a review console shortcut to reviewers", () => {
    mockedUseSession.mockReturnValue(sessionState({ ...adminUser, role: "reviewer" }));
    renderStatus();

    expect(screen.getByRole("link", { name: "Review console" })).toHaveAttribute(
      "href",
      "/reviewer",
    );
    expect(screen.queryByRole("link", { name: "Admin console" })).toBeNull();
  });

  it("does not present staff shortcuts to ordinary users", () => {
    mockedUseSession.mockReturnValue(sessionState({ ...adminUser, role: "user" }));
    renderStatus();

    expect(screen.queryByRole("link", { name: "Admin console" })).toBeNull();
    expect(screen.queryByRole("link", { name: "Review console" })).toBeNull();
    expect(screen.getByText("Signed in as admin@example.invalid")).toBeVisible();
  });
});
