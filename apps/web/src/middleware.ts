import { NextResponse, type NextRequest } from 'next/server';

export async function middleware(request: NextRequest) {
  // TODO: Enable Supabase auth once keys are configured
  // import { updateSession } from '@/lib/supabase/middleware';
  // return await updateSession(request);
  return NextResponse.next();
}

export const config = {
  matcher: [
    '/((?!_next/static|_next/image|favicon.ico|$).*)',
  ],
};
