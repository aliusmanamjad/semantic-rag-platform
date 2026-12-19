import { NextResponse, type NextRequest } from "next/server";

// UX-only guards. The backend re-authorizes every request (NFR-SEC-01); cookie
// presence and even a decoded expiry are not proof of a valid session and are
// never used for authorization.
const protectedPaths = ["/dashboard", "/chat", "/admin", "/reviewer", "/api-info"];
const guestPaths = ["/login", "/register"];

function decodeClaims(token: string): { exp?: number } | null {
  const payload = token.split(".")[1];
  if (payload === undefined) return null;
  try {
    const normalized = payload.replace(/-/g, "+").replace(/_/g, "/");
    const padded = normalized.padEnd(Math.ceil(normalized.length / 4) * 4, "=");
    return JSON.parse(atob(padded)) as { exp?: number };
  } catch {
    return null;
  }
}

/** True when an access cookie exists and its JWT expiry has not passed. */
function hasFreshAccessCookie(request: NextRequest): boolean {
  const token = request.cookies.get("access")?.value;
  if (token === undefined) return false;
  const claims = decodeClaims(token);
  if (claims === null) return false;
  return claims.exp === undefined || claims.exp * 1000 > Date.now();
}

export function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const signedIn = hasFreshAccessCookie(request);

  if (signedIn && guestPaths.includes(pathname)) {
    return NextResponse.redirect(new URL("/", request.url));
  }

  const isProtected = protectedPaths.some(
    (path) => pathname === path || pathname.startsWith(`${path}/`),
  );
  if (!signedIn && isProtected) {
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("next", `${pathname}${search}`);
    return NextResponse.redirect(loginUrl);
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    "/dashboard/:path*",
    "/chat/:path*",
    "/admin/:path*",
    "/reviewer/:path*",
    "/api-info/:path*",
    "/login",
    "/register",
  ],
};
