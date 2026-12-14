import { z } from '../../shared/api/validation-policy';
import { metricSchema, uuid } from '../../shared/api/schemas';
import { utcDay } from '../../shared/ui/dates';
const count = z.number().int().nonnegative().safe();
const timestamp = z.string().datetime({ offset: true });
function metric(unit: string) {
  return metricSchema.refine((value) => value.unit === unit, 'Unexpected metric unit');
}
export const analyticsSchema = z
  .object({
    campaign_id: uuid,
    product_id: uuid,
    date_start: utcDay,
    date_end: utcDay,
    currency: z.literal('MAD'),
    reporting_basis: z.literal('LATEST_PROVIDER_REPORTING_DAY_OBSERVATION'),
    cohort_basis: z.literal('ORDERS_TRACKED_CAMPAIGN_INTERACTION'),
    formula_version: z.literal('commerce-profitability-v1'),
    meta_label: z.literal('Meta-reported — informational only.'),
    spend_centimes: count.nullable(),
    impressions: count.nullable(),
    clicks: count.nullable(),
    meta_purchases: count.nullable(),
    commerce: z.object({
      placed: count.nullable(),
      confirmed: count.nullable(),
      shipped: count.nullable(),
      delivered: count.nullable(),
      cancelled: count.nullable(),
      returned: count.nullable(),
      pending: count.nullable(),
      confirmation_eligible: count.nullable(),
      delivery_attempted: count.nullable(),
    }),
    metrics: z.object({
      meta_roas: metric('ratio'),
      delivered_order_roas: metric('ratio'),
      cost_per_delivered_order: metric('centimes_per_order'),
      cancellation_rate_pct: metric('percent'),
      return_rate_pct: metric('percent'),
      net_revenue_centimes: metric('centimes'),
      delivery_cost_centimes: metric('centimes'),
      cogs_centimes: metric('centimes'),
      estimated_contribution_centimes: metric('centimes'),
      breakeven_delivered_roas: metric('ratio'),
    }),
    performance_days: count,
    commerce_days: count,
    performance_complete: z.boolean(),
    commerce_complete: z.boolean(),
    provisional: z.boolean(),
    performance_observed_at: timestamp.nullable(),
    commerce_observed_at: timestamp.nullable(),
    attribution_rule_versions: z.array(z.string()),
    source_versions: z.array(z.string()),
    configuration_versions: z.array(z.string()),
    reporting_timezones: z.array(z.string()),
    period_alignment_available: z.boolean(),
  })
  .refine((value) => value.date_start < value.date_end, 'Invalid reporting period');
export const analyticsListSchema = z.object({
  items: z.array(analyticsSchema),
  next_cursor: uuid.nullable(),
});
export const analyticsDailySchema = z.object({
  items: z.array(analyticsSchema),
  next_cursor: utcDay.nullable(),
});
export type Analytics = z.infer<typeof analyticsSchema>;
