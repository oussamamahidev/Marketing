import { z } from '../../shared/api/validation-policy';
import { campaignSchema, campaignStatus, uuid } from '../../shared/api/schemas';
export const campaignPageSchema = z.object({
  items: z.array(campaignSchema),
  next_cursor: uuid.nullable(),
});
export const campaignFiltersSchema = z
  .object({
    status: campaignStatus.optional(),
    product_id: uuid.optional(),
    ad_account_id: z.string().min(1).max(255).optional(),
    created_from: z.string().datetime({ offset: true }).optional(),
    created_to: z.string().datetime({ offset: true }).optional(),
  })
  .strict()
  .refine(
    (f) =>
      !f.created_from || !f.created_to || Date.parse(f.created_from) <= Date.parse(f.created_to),
    'Invalid created range',
  );
export const actionSchema = z.object({
  action: z.enum(['PAUSE', 'RESUME']),
  changed: z.boolean(),
  campaign: campaignSchema,
});
export type CampaignFilters = z.infer<typeof campaignFiltersSchema>;
export type StatusAction = z.infer<typeof actionSchema>;
