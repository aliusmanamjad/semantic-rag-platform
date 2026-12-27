import { http, HttpResponse } from "msw";
import { mockReviewerUser, mockUser } from "../fixtures";

// src/proxy.ts requires a JWT-shaped cookie with a future `exp` for UX-only
// route guards. This unsigned fixture token is never accepted by the backend.
const fixtureAccessToken =
  "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9." +
  "eyJzdWIiOiIwMDAwMDAwMC0wMDAwLTQwMDAtODAwMC0wMDAwMDAwMDAwMDEiLCJleHAiOjQxMDI0NDQ4MDB9." +
  "mock-signature";
const accessCookie = `access=${fixtureAccessToken}; Path=/; HttpOnly; SameSite=Lax`;
const mirroredAccessCookie = `access=${fixtureAccessToken}; path=/; SameSite=Lax`;
const refreshCookie = "refresh=fixture-refresh; Path=/api/v1/auth; HttpOnly; SameSite=Lax";
const clearedAccessCookie = "access=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax";
const reviewerRoleCookie = "mock_role=reviewer; Path=/; SameSite=Lax";
const clearedRoleCookie = "mock_role=; Path=/; Max-Age=0; SameSite=Lax";
let mockSessionUser = mockUser;

function roleFor(cookies: Record<string, string>) {
  return cookies.mock_role === "reviewer" ? mockReviewerUser : mockUser;
}

// MSW responses may not populate the browser cookie jar, but src/proxy.ts checks
// only cookie presence for UX redirects. This dev-only cookie keeps fixtures navigable.
function mirrorCookieForProxy(value: string): void {
  if (typeof document === "undefined") return;
  document.cookie = value;
}

export const authHandlers = [
  http.post("/api/v1/auth/register", () => {
    mockSessionUser = mockUser;
    mirrorCookieForProxy(mirroredAccessCookie);
    mirrorCookieForProxy(clearedRoleCookie);
    return HttpResponse.json(mockSessionUser, {
      status: 201,
      headers: { "Set-Cookie": accessCookie },
    });
  }),
  http.post("/api/v1/auth/login", async ({ request }) => {
    const body = (await request.json()) as { email?: string };
    mockSessionUser = body.email === mockReviewerUser.email ? mockReviewerUser : mockUser;
    mirrorCookieForProxy(mirroredAccessCookie);
    mirrorCookieForProxy(
      mockSessionUser.role === "reviewer" ? reviewerRoleCookie : clearedRoleCookie,
    );
    return HttpResponse.json(mockSessionUser, { headers: { "Set-Cookie": accessCookie } });
  }),
  http.post("/api/v1/auth/refresh", ({ cookies }) => {
    if (cookies.mock_signed_out === "1") {
      return HttpResponse.json(
        {
          error: {
            code: "UNAUTHORIZED",
            message: "Authentication is required.",
            request_id: "mock-signed-out",
          },
        },
        { status: 401 },
      );
    }
    mockSessionUser = roleFor(cookies);
    mirrorCookieForProxy(mirroredAccessCookie);
    const headers = new Headers();
    headers.append("Set-Cookie", accessCookie);
    headers.append("Set-Cookie", refreshCookie);
    return HttpResponse.json(mockSessionUser, { headers });
  }),
  http.post("/api/v1/auth/logout", () => {
    mockSessionUser = mockUser;
    mirrorCookieForProxy("access=; path=/; Max-Age=0; SameSite=Lax");
    mirrorCookieForProxy(clearedRoleCookie);
    return new HttpResponse(null, { status: 204, headers: { "Set-Cookie": clearedAccessCookie } });
  }),
  http.get("/api/v1/auth/me", ({ cookies }) => {
    if (cookies.mock_signed_out === "1") {
      return HttpResponse.json(
        {
          error: {
            code: "UNAUTHORIZED",
            message: "Authentication is required.",
            request_id: "mock-signed-out",
          },
        },
        { status: 401 },
      );
    }
    mockSessionUser = roleFor(cookies);
    return HttpResponse.json(mockSessionUser);
  }),
];
