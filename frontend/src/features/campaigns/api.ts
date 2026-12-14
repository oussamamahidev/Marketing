import type { ApiClient } from '../../shared/api/client';
import { ApiError } from '../../shared/api/errors';
import { campaignSchema, uuid } from '../../shared/api/schemas';
import { utcDay, nextUtcDay, type ReportingRange } from '../../shared/ui/dates';
import { analyticsSchema, analyticsListSchema, analyticsDailySchema } from '../analytics/contracts';
import { analysisSchema, recommendationsSchema } from '../recommendations/contracts';
import {
  actionSchema,
  campaignPageSchema,
  campaignFiltersSchema,
  type CampaignFilters,
} from './contracts';
function parameters(values: Record<string, string | undefined>) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(values)) if (value !== undefined) query.set(key, value);
  return query.size ? `?${query}` : '';
}
function range(window: ReportingRange) {
  utcDay.parse(window.date_start);
  utcDay.parse(window.date_end);
  if (window.date_start >= window.date_end) throw new ApiError('INVALID_PERIOD');
  return { date_start: window.date_start, date_end: window.date_end };
}
export class MonitoringApi {
  constructor(private readonly client: ApiClient) {}
  campaigns(filters: CampaignFilters = {}, cursor?: string, signal?: AbortSignal) {
    const allowed = campaignFiltersSchema.parse(filters);
    return this.client.request(
      `/api/v1/campaigns${parameters({ ...allowed, cursor: cursor ? uuid.parse(cursor) : undefined })}`,
      { schema: campaignPageSchema, signal },
    );
  }
  campaign(id: string, signal?: AbortSignal) {
    return this.client.request(`/api/v1/campaigns/${uuid.parse(id)}`, {
      schema: campaignSchema,
      signal,
    });
  }
  async action(id: string, action: 'PAUSE' | 'RESUME', key: string) {
    const response = await this.client.requestResponse(
      `/api/v1/campaigns/${uuid.parse(id)}/${action.toLowerCase()}`,
      { method: 'POST', idempotencyKey: key, schema: actionSchema },
    );
    if (
      ![200, 202].includes(response.status) ||
      response.data.action !== action ||
      response.data.campaign.campaign_id !== id
    )
      throw new ApiError('INVALID_RESPONSE', response.status, response.requestId);
    return response;
  }
  async analytics(window: ReportingRange, cursor?: string, signal?: AbortSignal) {
    const result = await this.client.request(
      `/api/v1/analytics/campaigns${parameters({ ...range(window), cursor: cursor ? uuid.parse(cursor) : undefined })}`,
      { schema: analyticsListSchema, signal },
    );
    if (
      result.items.some(
        (row) => row.date_start !== window.date_start || row.date_end !== window.date_end,
      )
    )
      throw new ApiError('INVALID_RESPONSE');
    return result;
  }
  async summary(id: string, window: ReportingRange, signal?: AbortSignal) {
    const result = await this.client.request(
      `/api/v1/analytics/campaigns/${uuid.parse(id)}${parameters(range(window))}`,
      { schema: analyticsSchema, signal },
    );
    if (
      result.campaign_id !== id ||
      result.date_start !== window.date_start ||
      result.date_end !== window.date_end
    )
      throw new ApiError('INVALID_RESPONSE');
    return result;
  }
  async daily(id: string, window: ReportingRange, cursor?: string, signal?: AbortSignal) {
    const result = await this.client.request(
      `/api/v1/analytics/campaigns/${uuid.parse(id)}/daily${parameters({ ...range(window), cursor: cursor ? utcDay.parse(cursor) : undefined })}`,
      { schema: analyticsDailySchema, signal },
    );
    if (
      result.items.some(
        (row) =>
          row.campaign_id !== id ||
          row.date_start < window.date_start ||
          row.date_end > window.date_end ||
          row.date_end !== nextUtcDay(row.date_start),
      )
    )
      throw new ApiError('INVALID_RESPONSE');
    return result;
  }
  async analyze(id: string, window: ReportingRange, key: string) {
    const response = await this.client.requestResponse(
      `/api/v1/campaigns/${uuid.parse(id)}/analyze`,
      {
        method: 'POST',
        body: range(window),
        idempotencyKey: key,
        deadlineMs: 75_000,
        schema: analysisSchema,
      },
    );
    if (![200, 201, 202].includes(response.status) || response.data.campaign_id !== id)
      throw new ApiError('INVALID_RESPONSE', response.status, response.requestId);
    return response.data;
  }
  async recommendations(id: string, cursor?: string, signal?: AbortSignal) {
    const result = await this.client.request(
      `/api/v1/campaigns/${uuid.parse(id)}/recommendations${parameters({ cursor: cursor ? uuid.parse(cursor) : undefined })}`,
      { schema: recommendationsSchema, signal },
    );
    if (result.items.some((row) => row.campaign_id !== id)) throw new ApiError('INVALID_RESPONSE');
    return result;
  }
}
