import { z } from '../../shared/api/validation-policy';
import { uuid } from '../../shared/api/schemas';
const integer = z.number().int().safe();
const signal = z.enum([
  'INSUFFICIENT_DATA',
  'STOCK_RISK',
  'HIGH_RETURNS',
  'HIGH_CANCELLATIONS',
  'LOW_MARGIN',
  'MIXED_SIGNALS',
  'LOSS_MAKING',
  'POSITIVE_CONTRIBUTION',
]);
const confidence = z.enum(['LOW', 'MODERATE', 'HIGH']);
export const evidenceSchema = z
  .object({
    id: z.string(),
    value: z.union([integer, z.string(), z.null()]),
    unit: z.string(),
    status: z.enum(['AVAILABLE', 'ESTIMATED', 'UNAVAILABLE']),
    reason: z.string().nullable(),
    numerator: integer.nullable(),
    denominator: integer.nullable(),
  })
  .strict();
const recommendationSchema = z
  .object({
    type: z.enum([
      'MONITOR',
      'REVIEW_INVENTORY',
      'REVIEW_FULFILLMENT',
      'REVIEW_CREATIVE',
      'PAUSE',
      'INCREASE_BUDGET',
      'REDUCE_BUDGET',
    ]),
    suggested_change: z.object({ daily_budget_centimes: integer.positive() }).strict().nullable(),
    evidence: z.array(evidenceSchema).min(1),
    confidence,
    caveats: z.array(z.string()).min(1),
    requires_approval: z.boolean(),
  })
  .strict();
export const diagnosisSchema = z
  .object({
    status: z.enum(['READY', 'INSUFFICIENT_DATA']),
    signal,
    summary: z.string(),
    evidence: z.array(evidenceSchema).min(1),
    likely_causes: z.array(
      z
        .object({ signal, statement: z.string(), evidence_ids: z.array(z.string()).min(1) })
        .strict(),
    ),
    recommendations: z.array(recommendationSchema),
    confidence,
    caveats: z.array(z.string()).min(1),
  })
  .strict();
const safeJson: z.ZodType<unknown> = z.lazy(() =>
  z.union([
    z.string(),
    z.boolean(),
    integer,
    z.null(),
    z.array(safeJson),
    z.record(z.string(), safeJson),
  ]),
);
export const analysisSchema = z
  .object({
    run_id: uuid,
    campaign_id: uuid,
    status: z.enum(['RUNNING', 'COMPLETED', 'INSUFFICIENT_DATA', 'FAILED']),
    requested_at: z.string().datetime({ offset: true }),
    prompt_version: z.string(),
    model_versions: z.array(z.string()),
    evidence_digest: z.string().nullable(),
    evidence_snapshot: z.record(z.string(), safeJson).nullable(),
    diagnosis: diagnosisSchema.nullable(),
    executable: z.literal(false),
  })
  .superRefine((value, ctx) => {
    if (
      (['RUNNING', 'FAILED'].includes(value.status) && value.diagnosis !== null) ||
      (value.status === 'COMPLETED' && value.diagnosis?.status !== 'READY') ||
      (value.status === 'INSUFFICIENT_DATA' && value.diagnosis?.status !== 'INSUFFICIENT_DATA')
    )
      ctx.addIssue({ code: 'custom', message: 'Inconsistent diagnosis state' });
  });
export const recommendationsSchema = z.object({
  items: z.array(analysisSchema),
  next_cursor: uuid.nullable(),
});
export type AnalysisRun = z.infer<typeof analysisSchema>;
