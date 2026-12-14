import { useQuery } from '@tanstack/react-query';
import { useIdentity, useRuntime, useScope } from '../../app/context';
import { uuid } from '../../shared/api/schemas';
import { campaignFiltersSchema, type CampaignFilters } from './contracts';
export function useCampaigns(cursor?: string, filters: CampaignFilters = {}, valid = true) {
  const { monitoring, identity } = useRuntime();
  const snapshot = useIdentity();
  const scope = useScope();
  return useQuery({
    queryKey: [...scope, 'campaigns', filters, cursor ?? null],
    enabled:
      valid &&
      campaignFiltersSchema.safeParse(filters).success &&
      (!cursor || uuid.safeParse(cursor).success) &&
      snapshot.phase === 'authenticated' &&
      identity.has('ads.read'),
    queryFn: ({ signal }) => monitoring.api.campaigns(filters, cursor, signal),
  });
}
export function useCampaign(id: string | undefined) {
  const { monitoring, identity } = useRuntime();
  const snapshot = useIdentity();
  const scope = useScope();
  return useQuery({
    queryKey: [...scope, 'campaign', id],
    enabled:
      snapshot.phase === 'authenticated' && identity.has('ads.read') && uuid.safeParse(id).success,
    queryFn: ({ signal }) => monitoring.api.campaign(id!, signal),
  });
}
