export const PROVIDER_URL = 'https://api.resend.com/emails';
export type ProviderFetch = (input: string | URL | Request, init?: RequestInit) => Promise<Response>;
export type ProviderResponseFormat = 'json' | 'nonjson' | 'none';

export async function readProviderResponse(provider: Response, limit = 16 * 1024): Promise<{ responseFormat: 'json' | 'nonjson'; data?: unknown }> {
  if (!provider.body) return { responseFormat: 'nonjson' };
  const reader = provider.body.getReader();
  const chunks: Uint8Array[] = [];
  let length = 0;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      length += value.byteLength;
      if (length > limit) {
        try { await reader.cancel(); } catch { /* Do not expose stream errors. */ }
        return { responseFormat: 'nonjson' };
      }
      chunks.push(value);
    }
  } finally { reader.releaseLock(); }
  const bytes = new Uint8Array(length);
  let offset = 0;
  for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
  try { return { responseFormat: 'json', data: JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes)) }; }
  catch { return { responseFormat: 'nonjson' }; }
}
