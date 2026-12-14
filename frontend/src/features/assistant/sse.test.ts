import { describe, expect, it } from 'vitest';
import { frame, stream, operationId } from '../../test/assistantData';
import { SseParser, type SseFrame } from './sse';
import { decodeFrame } from './contracts';
function collect(raw: string, size: number) {
  const events: SseFrame[] = [],
    parser = new SseParser((value) => events.push(value));
  const bytes = new TextEncoder().encode(raw);
  for (let start = 0; start < bytes.length; start += size)
    parser.push(bytes.slice(start, start + size));
  parser.finish();
  return events;
}
describe('incremental UTF-8 SSE', () => {
  it.each([1, 2, 3, 7, 19, 128])('handles byte fragments of width %s and CRLF', (width) => {
    const events = collect(stream('explain_campaign').replaceAll('\n', '\r\n'), width);
    expect(events).toHaveLength(3);
    const value = decodeFrame(events[1]!, operationId);
    expect(value.type).toBe('text');
    if (value.type === 'text') expect(value.data.display).toContain('مرحبا');
  });
  it('supports comments, multiline data and ignores retry directives', () => {
    const raw =
      ': keepalive\nretry: 1\n\n' +
      frame('status', { status: 'RUNNING' }).replace('"data":', '\ndata: "data":');
    const events = collect(raw, 1);
    expect(events).toHaveLength(1);
    expect(decodeFrame(events[0]!).type).toBe('status');
  });
  it('deduplicates identical IDs while rejecting altered data on the same ID', () => {
    const first = frame('status', { status: 'RUNNING' });
    expect(collect(first + first, 3)).toHaveLength(1);
    expect(() => collect(first + frame('status', { status: 'FAILED' }), 3)).toThrow();
  });
  it('does not dispatch an incomplete frame at EOF', () => {
    expect(collect(frame('status', { status: 'RUNNING' }).trimEnd(), 1)).toEqual([]);
  });
  it('rejects malformed UTF-8 and frontend resource-limit excesses', () => {
    expect(() => new SseParser(() => {}).push(new Uint8Array([0xff]))).toThrow();
    const limits = { maxFrameChars: 12, maxStreamChars: 24, maxFrames: 1 };
    expect(() =>
      new SseParser(() => {}, limits).push(new TextEncoder().encode('data: ' + 'x'.repeat(20))),
    ).toThrow();
    expect(() =>
      new SseParser(() => {}, { ...limits, maxFrameChars: 1000 }).push(
        new TextEncoder().encode('x'.repeat(25)),
      ),
    ).toThrow();
    const raw =
      frame('status', { status: 'RUNNING' }) +
      frame('done', { status: 'RUNNING', poll_required: true }, 1);
    expect(() =>
      new SseParser(() => {}, { maxFrameChars: 1000, maxStreamChars: 4000, maxFrames: 1 }).push(
        new TextEncoder().encode(raw),
      ),
    ).toThrow();
  });
  it('rejects unknown event kinds and malformed envelopes', () => {
    for (const raw of [
      frame('token', { text: 'no token event' }),
      `id: ${operationId}:0\nevent: status\ndata: not-json\n\n`,
    ]) {
      expect(() => {
        const p = new SseParser((value) => decodeFrame(value));
        p.push(new TextEncoder().encode(raw));
      }).toThrow();
    }
  });
});
