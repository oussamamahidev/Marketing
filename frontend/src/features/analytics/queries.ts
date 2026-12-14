import { useQuery } from '@tanstack/react-query';
import { useRuntime, useIdentity, useScope } from '../../app/context';
import type { ReportingRange } from '../../shared/ui/dates';
import { uuid } from '../../shared/api/schemas';
export function useAnalytics(range: ReportingRange | undefined, cursor?: string) {
  const { monitoring, identity } = useRuntime();
  const scope = useScope(),
    snapshot = useIdentity();
  return useQuery({
    queryKey: [...scope, 'analytics', range, cursor ?? null],
    enabled:
      !!range &&
      (!cursor || uuid.safeParse(cursor).success) &&
      snapshot.phase === 'authenticated' &&
      identity.has('ads.read'),
    queryFn: ({ signal }) => monitoring.api.analytics(range!, cursor, signal),
  });
}
export function useSummary(id: string | undefined, range: ReportingRange | undefined) {
  const { monitoring, identity } = useRuntime();
  const scope = useScope(),
    snapshot = useIdentity();
  return useQuery({
    queryKey: [...scope, 'analytics', id, range],
    enabled:
      !!range &&
      uuid.safeParse(id).success &&
      snapshot.phase === 'authenticated' &&
      identity.has('ads.read'),
    queryFn: ({ signal }) => monitoring.api.summary(id!, range!, signal),
  });
}
export function useDaily(
  id: string | undefined,
  range: ReportingRange | undefined,
  cursor?: string,
  valid = true,
) {
  const { monitoring, identity } = useRuntime();
  const scope = useScope(),
    snapshot = useIdentity();
  return useQuery({
    queryKey: [...scope, 'daily', id, range, cursor ?? null],
    enabled:
      valid &&
      !!range &&
      uuid.safeParse(id).success &&
      snapshot.phase === 'authenticated' &&
      identity.has('ads.read'),
    queryFn: ({ signal }) => monitoring.api.daily(id!, range!, cursor, signal),
  });
}
