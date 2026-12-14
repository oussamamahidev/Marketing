import type { ApiClient } from '../../shared/api/client';
import { ApiError } from '../../shared/api/errors';
import { uuid } from '../../shared/api/schemas';
import { operationSchema, threadSchema, threadViewSchema } from './contracts';
export class AssistantApi {
  constructor(readonly client: ApiClient) {}
  create() {
    return this.client.request('/api/v1/assistant/threads', {
      method: 'POST',
      schema: threadSchema,
    });
  }
  thread(id: string, signal?: AbortSignal) {
    return this.client.request(`/api/v1/assistant/threads/${uuid.parse(id)}`, {
      schema: threadViewSchema,
      signal,
    });
  }
  async operation(thread: string, operation: string, signal?: AbortSignal) {
    const epoch = this.client.identity.getSnapshot().epoch;
    const receipt = await this.client.request(
      `/api/v1/assistant/threads/${uuid.parse(thread)}/operations/${uuid.parse(operation)}`,
      { schema: operationSchema, signal },
    );
    if (!this.client.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
    if (receipt.thread_id !== thread || receipt.operation_id !== operation)
      throw new ApiError('INVALID_RESPONSE');
    return receipt;
  }
}
