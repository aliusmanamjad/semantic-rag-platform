import { http, HttpResponse } from "msw";
import { mockUser } from "../fixtures";

const accessCookie = "access=fixture-access; Path=/; HttpOnly; SameSite=Lax";
const refreshCookie = "refresh=fixture-refresh; Path=/api/v1/auth; HttpOnly; SameSite=Lax";
const clearedAccessCookie = "access=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax";

// MSW responses may not populate the browser cookie jar, but src/proxy.ts checks
// only cookie presence for UX redirects. This dev-only cookie keeps fixtures navigable.
function mirrorCookieForProxy(value: string): void {
  if (typeof document === "undefined") return;
  document.cookie = value;
}

export const authHandlers = [
  http.post("/api/v1/auth/register", () => {
    mirrorCookieForProxy("access=fixture-access; path=/; SameSite=Lax");
    return HttpResponse.json(mockUser, { status: 201, headers: { "Set-Cookie": accessCookie } });
  }),
  http.post("/api/v1/auth/login", () => {
    mirrorCookieForProxy("access=fixture-access; path=/; SameSite=Lax");
    return HttpResponse.json(mockUser, { headers: { "Set-Cookie": accessCookie } });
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
    mirrorCookieForProxy("access=fixture-access; path=/; SameSite=Lax");
    const headers = new Headers();
    headers.append("Set-Cookie", accessCookie);
    headers.append("Set-Cookie", refreshCookie);
    return HttpResponse.json(mockUser, { headers });
  }),
  http.post("/api/v1/auth/logout", () => {
    mirrorCookieForProxy("access=; path=/; Max-Age=0; SameSite=Lax");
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
    return HttpResponse.json(mockUser);
  }),
];
