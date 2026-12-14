import { NextResponse, type NextRequest } from "next/server";

// UX-only guards. The backend re-authorizes every request (NFR-SEC-01); cookie
// presence is not proof of a valid session and is never used for authorization.
const protectedPaths = ["/dashboard", "/chat", "/admin", "/reviewer", "/api-info"];
const guestPaths = ["/login", "/register"];

export function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const hasAccessCookie = request.cookies.has("access");

  if (hasAccessCookie && guestPaths.includes(pathname)) {
    return NextResponse.redirect(new URL("/", request.url));
  }

  const isProtected = protectedPaths.some(
    (path) => pathname === path || pathname.startsWith(`${path}/`),
  );
  if (!hasAccessCookie && isProtected) {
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
