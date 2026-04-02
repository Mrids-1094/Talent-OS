import { NextRequest, NextResponse } from "next/server";

const PERSONA_ROUTES = ["/recruiter", "/manager", "/employee"];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Check if this is a persona route
  const isPersonaRoute = PERSONA_ROUTES.some((r) => pathname.startsWith(r));
  if (!isPersonaRoute) return NextResponse.next();

  // In production you'd validate a session cookie here.
  // For now, we allow all traffic and rely on API-level JWT auth.
  return NextResponse.next();
}

export const config = {
  matcher: ["/recruiter/:path*", "/manager/:path*", "/employee/:path*"],
};
