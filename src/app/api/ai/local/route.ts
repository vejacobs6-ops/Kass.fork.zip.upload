import { NextResponse } from 'next/server';
import { withAuth, AuthenticatedRequest } from '@/middleware/auth';
import { getLocalAIUrl, isLocalAIConfigured } from '@/lib/services/OpenAIService';

export const GET = withAuth(async (req: AuthenticatedRequest) => {
  try {
    const { searchParams } = new URL(req.url);
    const target = searchParams.get('stats') === 'true' ? '/ai/stats' : '/ai/health';

    const res = await fetch(`${getLocalAIUrl()}${target}`, {
      signal: AbortSignal.timeout(10000),
    });
    const data = await res.json().catch(() => null);

    return NextResponse.json({
      success: res.ok,
      configured: isLocalAIConfigured(),
      endpoint: target,
      data,
      timestamp: new Date().toISOString(),
    });
  } catch (error: any) {
    return NextResponse.json(
      {
        success: false,
        configured: isLocalAIConfigured(),
        error: error?.message || 'Local AI server unreachable',
      },
      { status: 502 }
    );
  }
});

export const POST = withAuth(async (req: AuthenticatedRequest) => {
  try {
    const body = await req.json();
    const query = String(body?.query || '').trim();
    const project = typeof body?.project === 'string' ? body.project : 'kommandra-ops';
    const action = body?.action === 'memory' ? '/ai/memory' : '/ai/chat';

    if (!query) {
      return NextResponse.json(
        { success: false, error: 'A query is required.' },
        { status: 400 }
      );
    }

    const res = await fetch(`${getLocalAIUrl()}${action}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, project }),
      signal: AbortSignal.timeout(120000),
    });
    const data = await res.json().catch(() => null);

    return NextResponse.json({
      success: res.ok && Boolean(data?.text || data?.status === 'success'),
      model: data?.model,
      reply: data?.text,
      data,
      timestamp: new Date().toISOString(),
    });
  } catch (error: any) {
    return NextResponse.json(
      {
        success: false,
        error: error?.message || 'Local AI server unreachable',
      },
      { status: 502 }
    );
  }
});
