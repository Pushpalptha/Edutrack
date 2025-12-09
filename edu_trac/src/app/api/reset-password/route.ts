import { NextResponse } from 'next/server';

export async function POST(req: Request) {
  const { token, password } = await req.json().catch(() => ({}));

  if (!token || !password) {
    return NextResponse.json({ error: 'Token and password are required.' }, { status: 400 });
  }

  // TODO: validate token and update password in your backend
  console.log('Reset password request:', { token });

  return NextResponse.json(
    { message: 'Password has been successfully updated.' },
    { status: 200 }
  );
}