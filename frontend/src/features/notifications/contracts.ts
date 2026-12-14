import { z } from '../../shared/api/validation-policy';
import { uuid } from '../../shared/api/schemas';
export const notificationSchema = z.object({
  notification_id: uuid,
  kind: z.enum([
    'CONNECTION_EXPIRED',
    'PUBLICATION_SUCCEEDED',
    'PUBLICATION_FAILED',
    'STOCK_RISK',
    'RECOMMENDATION_AVAILABLE',
    'ADMIN_DISABLED_WRITES',
  ]),
  object_id: uuid.nullable(),
  created_at: z.string().datetime({ offset: true }),
  read_at: z.string().datetime({ offset: true }).nullable(),
  message: z.string(),
});
export const notificationPage = z.object({
  items: z.array(notificationSchema),
  next_cursor: uuid.nullable(),
});
export type Notification = z.infer<typeof notificationSchema>;
// Verified against NotificationRepository refresh/create calls. Never navigate model text.
export function notificationTarget(item: Notification): string | undefined {
  if (!item.object_id) return undefined;
  if (item.kind === 'CONNECTION_EXPIRED') return '/connections';
  if (item.kind === 'PUBLICATION_FAILED') return `/proposals/${item.object_id}`;
  if (['PUBLICATION_SUCCEEDED', 'STOCK_RISK', 'RECOMMENDATION_AVAILABLE'].includes(item.kind))
    return `/campaigns/${item.object_id}`;
  return undefined;
}
