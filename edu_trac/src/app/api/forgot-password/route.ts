import { NextResponse } from 'next/server';

export async function POST(req: Request) {
  const { email } = await req.json().catch(() => ({}));
  
  if (!email) {
    return NextResponse.json({ error: 'Email is required.' }, { status: 400 });
  }

  // TODO: integrate with your backend to send reset email
  console.log('Forgot password request for:', email);
  
  return NextResponse.json(
    { message: 'If that email exists in our system, a reset link has been sent.' },
    { status: 200 }
  );
}