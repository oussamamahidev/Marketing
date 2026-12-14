import { ApiError } from '../../shared/api/errors';
import { assistantTransport } from './policy';
export interface ParserLimits {
  maxFrameChars: number;
  maxStreamChars: number;
  maxFrames: number;
}
export interface SseFrame {
  id: string;
  event: string;
  data: string;
}
// Delimit incrementally; never turn EOF into a fabricated complete frame.
export class SseParser {
  private decoder = new TextDecoder('utf-8', { fatal: true });
  private buffer = '';
  private data: string[] = [];
  private event = '';
  private id = '';
  private frameChars = 0;
  private total = 0;
  private frames = 0;
  private seen = new Map<string, string>();
  constructor(
    private dispatch: (frame: SseFrame) => void,
    private limits: ParserLimits = assistantTransport,
  ) {}
  push(bytes: Uint8Array) {
    try {
      this.feed(this.decoder.decode(bytes, { stream: true }));
    } catch (error) {
      throw error instanceof ApiError ? error : new ApiError('INVALID_RESPONSE');
    }
  }
  finish() {
    try {
      this.feed(this.decoder.decode());
    } catch {
      throw new ApiError('INVALID_RESPONSE');
    }
    // A final CR terminates a line, but an unterminated data frame is discarded.
    if (this.buffer.endsWith('\r')) {
      this.line(this.buffer.slice(0, -1));
      this.buffer = '';
    }
  }
  private feed(text: string) {
    this.total += text.length;
    if (this.total > this.limits.maxStreamChars) throw new ApiError('INVALID_RESPONSE');
    this.buffer += text;
    while (true) {
      const index = this.buffer.search(/[\r\n]/);
      if (index < 0 || (this.buffer[index] === '\r' && index === this.buffer.length - 1)) break;
      const width = this.buffer[index] === '\r' && this.buffer[index + 1] === '\n' ? 2 : 1;
      const line = this.buffer.slice(0, index);
      this.buffer = this.buffer.slice(index + width);
      this.line(line);
    }
    if (this.buffer.length + this.frameChars > this.limits.maxFrameChars)
      throw new ApiError('INVALID_RESPONSE');
  }
  private line(line: string) {
    this.frameChars += line.length + 1;
    if (this.frameChars > this.limits.maxFrameChars) throw new ApiError('INVALID_RESPONSE');
    if (!line) {
      if (this.data.length) {
        if (++this.frames > this.limits.maxFrames) throw new ApiError('INVALID_RESPONSE');
        const frame = { id: this.id, event: this.event, data: this.data.join('\n') };
        const signature = JSON.stringify([frame.event, frame.data]);
        if (!frame.id || frame.id.includes('\0')) throw new ApiError('INVALID_RESPONSE');
        const prior = this.seen.get(frame.id);
        if (prior !== undefined && prior !== signature) throw new ApiError('INVALID_RESPONSE');
        if (prior === undefined) {
          this.seen.set(frame.id, signature);
          this.dispatch(frame);
        }
      }
      this.data = [];
      this.id = '';
      this.event = '';
      this.frameChars = 0;
      return;
    }
    if (line.startsWith(':')) return;
    const colon = line.indexOf(':');
    const name = colon < 0 ? line : line.slice(0, colon);
    let value = colon < 0 ? '' : line.slice(colon + 1);
    if (value.startsWith(' ')) value = value.slice(1);
    if (name === 'data') this.data.push(value);
    else if (name === 'event') this.event = value;
    else if (name === 'id') this.id = value;
    // Standard unknown SSE fields (including retry) never trigger resubmission.
  }
}
