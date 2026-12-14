// Pure synthetic reporting data shared by isolated tests only.
import type { Analytics } from '../features/analytics/contracts';
import type { AnalysisRun } from '../features/recommendations/contracts';
import type { Campaign } from '../shared/api/schemas';
export const campaignId = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
export const secondId = 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb';
export const productId = '66666666-6666-4666-8666-666666666666';
export const runId = 'cccccccc-cccc-4ccc-8ccc-cccccccccccc';
export const windowRange = { date_start: '2026-10-01', date_end: '2026-10-04' };
export const campaign: Campaign = {
  campaign_id: campaignId,
  product_id: productId,
  ad_account_id: 'act_fixture',
  status: 'ACTIVE',
  created_at: '2026-10-01T00:00:00Z',
  updated_at: '2026-10-02T12:00:00Z',
  external_campaign_id: 'fixture-campaign',
  external_status: 'ACTIVE',
  failure_code: null,
  upstream_state_warning: null,
};
export const report: Analytics = {
  campaign_id: campaignId,
  product_id: productId,
  ...windowRange,
  currency: 'MAD',
  reporting_basis: 'LATEST_PROVIDER_REPORTING_DAY_OBSERVATION',
  cohort_basis: 'ORDERS_TRACKED_CAMPAIGN_INTERACTION',
  formula_version: 'commerce-profitability-v1',
  meta_label: 'Meta-reported — informational only.',
  spend_centimes: 10000,
  impressions: 3000,
  clicks: 30,
  meta_purchases: 3,
  commerce: {
    placed: 40,
    confirmed: 35,
    shipped: 30,
    delivered: 5,
    cancelled: 4,
    returned: 1,
    pending: 5,
    confirmation_eligible: 40,
    delivery_attempted: 30,
  },
  metrics: {
    meta_roas: {
      value: '3.000000',
      unit: 'ratio',
      status: 'AVAILABLE',
      reason: null,
      numerator: 3,
      denominator: 1,
    },
    delivered_order_roas: {
      value: '2.500000',
      unit: 'ratio',
      status: 'AVAILABLE',
      reason: null,
      numerator: 5,
      denominator: 2,
    },
    cost_per_delivered_order: {
      value: '2000.333333',
      unit: 'centimes_per_order',
      status: 'AVAILABLE',
      reason: null,
      numerator: 6001,
      denominator: 3,
    },
    cancellation_rate_pct: {
      value: '10.000000',
      unit: 'percent',
      status: 'AVAILABLE',
      reason: null,
      numerator: 10,
      denominator: 1,
    },
    return_rate_pct: {
      value: null,
      unit: 'percent',
      status: 'UNAVAILABLE',
      reason: 'INSUFFICIENT_DATA',
    },
    net_revenue_centimes: { value: 25000, unit: 'centimes', status: 'AVAILABLE', reason: null },
    delivery_cost_centimes: { value: 1750, unit: 'centimes', status: 'ESTIMATED', reason: null },
    cogs_centimes: { value: null, unit: 'centimes', status: 'UNAVAILABLE', reason: 'MISSING_COGS' },
    estimated_contribution_centimes: {
      value: 4200,
      unit: 'centimes',
      status: 'ESTIMATED',
      reason: null,
    },
    breakeven_delivered_roas: {
      value: '1.600000',
      unit: 'ratio',
      status: 'ESTIMATED',
      reason: null,
      numerator: 8,
      denominator: 5,
    },
  },
  performance_days: 3,
  commerce_days: 2,
  performance_complete: true,
  commerce_complete: false,
  provisional: true,
  performance_observed_at: '2026-10-04T08:00:00Z',
  commerce_observed_at: '2026-10-05T08:00:00Z',
  attribution_rule_versions: ['fixture-attribution-v1'],
  source_versions: ['fixture-orders-v1'],
  configuration_versions: ['fixture-config-v1'],
  reporting_timezones: ['Africa/Casablanca'],
  period_alignment_available: false,
};
export const daily: Analytics[] = ['2026-10-01', '2026-10-02', '2026-10-03'].map((date, index) => ({
  ...report,
  date_start: date,
  date_end: `2026-10-0${index + 2}`,
  spend_centimes: index === 0 ? 0 : index === 1 ? null : 10000,
  impressions: index === 1 ? null : 1500,
  clicks: index === 0 ? 0 : index === 1 ? null : 30,
  metrics: {
    ...report.metrics,
    delivered_order_roas:
      index === 0
        ? { value: null, unit: 'ratio', status: 'UNAVAILABLE', reason: 'ZERO_AD_SPEND' }
        : report.metrics.delivered_order_roas,
    estimated_contribution_centimes:
      index === 1
        ? { value: null, unit: 'centimes', status: 'UNAVAILABLE', reason: 'MISSING_PERFORMANCE' }
        : report.metrics.estimated_contribution_centimes,
  },
}));
export const run: AnalysisRun = {
  run_id: runId,
  campaign_id: campaignId,
  status: 'COMPLETED',
  requested_at: '2026-10-05T12:00:00Z',
  prompt_version: 'fixture-diagnosis-v1',
  model_versions: ['fixture-model-v1'],
  evidence_digest: 'fixture-evidence-digest',
  evidence_snapshot: {
    date_start: windowRange.date_start,
    date_end: windowRange.date_end,
    as_of: '2026-10-05T12:00:00Z',
    provenance: ['fixture-source'],
  },
  executable: false,
  diagnosis: {
    status: 'READY',
    signal: 'POSITIVE_CONTRIBUTION',
    summary: 'Fixture delivered evidence supports considered monitoring.',
    evidence: [
      {
        id: 'analytics.delivered_order_roas',
        value: '5/2',
        unit: 'ratio',
        status: 'AVAILABLE',
        reason: null,
        numerator: 5,
        denominator: 2,
      },
    ],
    likely_causes: [
      {
        signal: 'POSITIVE_CONTRIBUTION',
        statement: 'Recognized fixture outcomes support this advice.',
        evidence_ids: ['analytics.delivered_order_roas'],
      },
    ],
    recommendations: [
      {
        type: 'INCREASE_BUDGET',
        suggested_change: { daily_budget_centimes: 8000 },
        evidence: [
          {
            id: 'analytics.delivered_order_roas',
            value: '5/2',
            unit: 'ratio',
            status: 'AVAILABLE',
            reason: null,
            numerator: 5,
            denominator: 2,
          },
        ],
        confidence: 'MODERATE',
        caveats: ['Advice is not a mutation authorization.'],
        requires_approval: true,
      },
    ],
    confidence: 'MODERATE',
    caveats: ['Contribution uses captured delivery assumptions.'],
  },
};
