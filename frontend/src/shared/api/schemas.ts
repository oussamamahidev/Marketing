import { z } from './validation-policy';
import type { components } from './generated';
export const uuid = z.string().uuid();
const timestamp = z.string().datetime({ offset: true });
export const connectionSchema: z.ZodType<components['schemas']['ConnectionOut']> = z.object({
  connection_id: uuid,
  status: z.string(),
  scopes: z.array(z.string()),
  expires_at: timestamp.nullable(),
  created_at: timestamp,
});
export const accountSchema: z.ZodType<components['schemas']['MetaAdAccount']> = z.object({
  external_account_id: z.string().min(1),
  name: z.string(),
  currency: z.string(),
  is_active: z.boolean(),
});
export const campaignStatus = z.enum([
  'DRAFT',
  'PENDING_APPROVAL',
  'READY_TO_PUBLISH',
  'PUBLISHING',
  'PUBLISHED',
  'PAUSED',
  'ACTIVE',
  'RECONCILIATION_REQUIRED',
  'FAILED',
]);
export const campaignSchema: z.ZodType<components['schemas']['CampaignOut']> = z.object({
  campaign_id: uuid,
  product_id: uuid,
  ad_account_id: z.string(),
  status: campaignStatus,
  created_at: timestamp,
  updated_at: timestamp,
  external_campaign_id: z.string().nullable(),
  external_status: z.string().nullable(),
  failure_code: z.string().nullable(),
  upstream_state_warning: z.literal('UPSTREAM_STATE_UNCERTAIN').nullable(),
});
export const metricSchema: z.ZodType<components['schemas']['MetricOut']> = z.object({
  value: z.union([z.number().int().safe(), z.string().regex(/^-?\d+(?:\.\d+)?$/), z.null()]),
  unit: z.string(),
  status: z.enum(['AVAILABLE', 'ESTIMATED', 'UNAVAILABLE']),
  reason: z
    .enum([
      'MISSING_PERFORMANCE',
      'PERIOD_ALIGNMENT_UNAVAILABLE',
      'MISSING_COMMERCE',
      'ATTRIBUTION_UNAVAILABLE',
      'INCOMPATIBLE_ATTRIBUTION',
      'CURRENCY_MISMATCH',
      'ZERO_AD_SPEND',
      'NO_DELIVERED_ORDERS',
      'MISSING_REVENUE',
      'MISSING_COGS',
      'MISSING_DENOMINATOR',
      'INSUFFICIENT_DATA',
      'INCONSISTENT_ACCOUNTING',
      'META_VALUE_UNAVAILABLE',
      'NOT_VIABLE',
    ])
    .nullable(),
  numerator: z.number().int().safe().nullable().optional(),
  denominator: z.number().int().positive().safe().nullable().optional(),
});
export type Connection = z.infer<typeof connectionSchema>;
export type AdAccount = z.infer<typeof accountSchema>;
export type Campaign = z.infer<typeof campaignSchema>;
export type Metric = z.infer<typeof metricSchema>;
