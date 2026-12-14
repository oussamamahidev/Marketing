import { useQuery } from '@tanstack/react-query';
import { useIdentity, useRuntime, useScope } from '../../app/context';
import { uuid } from '../../shared/api/schemas';
import { usePageVisible } from '../../shared/ui/visibility';
import { notificationPage } from './contracts';
// One minute is a browser refresh cadence, not the backend's admission policy.
export const notificationPolicy = Object.freeze({ pollIntervalMs: 60_000 });
export function useNotifications(unreadOnly = false, cursor?: string) {
  const { api, identity } = useRuntime();
  const snapshot = useIdentity(),
    scope = useScope(),
    visible = usePageVisible();
  return useQuery({
    queryKey: [...scope, 'notifications', unreadOnly, cursor ?? null],
    enabled:
      snapshot.phase === 'authenticated' &&
      identity.has('ads.read') &&
      (!cursor || uuid.safeParse(cursor).success),
    queryFn: ({ signal }) => {
      const params = new URLSearchParams();
      if (unreadOnly) params.set('unread_only', 'true');
      if (cursor) params.set('cursor', uuid.parse(cursor));
      return api.request(`/api/v1/notifications${params.size ? '?' + params : ''}`, {
        schema: notificationPage,
        signal,
      });
    },
    refetchInterval: visible ? notificationPolicy.pollIntervalMs : false,
    refetchIntervalInBackground: false,
  });
}
