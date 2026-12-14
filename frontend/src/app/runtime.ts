import '../shared/api/validation-policy';
import { AssistantApi } from '../features/assistant/api';
import { AssistantWorkspace } from '../features/assistant/workspace';
import { MonitoringApi } from '../features/campaigns/api';
import {
  MonitoringOperations,
  monitoringReadiness,
  type MonitoringReadiness,
} from '../features/campaigns/operations';
import { createAppRouter } from './App';
import { QueryClient } from '@tanstack/react-query';
import { IdentityStore } from '../features/auth/store';
import { resolveHost, type HostIdentityAdapter } from '../features/auth/host';
import { ApiClient, apiOrigin, transportPolicy } from '../shared/api/client';
import { ProposalApi } from '../features/proposals/api';
import {
  ProposalWorkspace,
  releaseReadiness,
  type ProposalReadiness,
} from '../features/proposals/workspace';
import { readRetry } from '../shared/api/errors';

export function createRuntime(
  host: HostIdentityAdapter | undefined = resolveHost(),
  origin = apiOrigin(import.meta.env.VITE_API_BASE_URL),
  proposalReadiness: Readonly<ProposalReadiness> = releaseReadiness,
  readiness: Readonly<MonitoringReadiness> = monitoringReadiness,
) {
  const identity = new IdentityStore(host);
  const query = new QueryClient({
    defaultOptions: {
      queries: {
        networkMode: 'always',
        retry: readRetry,
        retryDelay: transportPolicy.readRetryDelayMs,
        refetchOnWindowFocus: false,
        refetchOnReconnect: false,
        staleTime: 30_000,
      },
      mutations: { retry: false, networkMode: 'always' },
    },
  });
  const api = new ApiClient(identity, origin);
  const proposals = new ProposalWorkspace(identity, new ProposalApi(api), proposalReadiness);
  const assistant = new AssistantWorkspace(identity, new AssistantApi(api), proposalReadiness);
  const monitoring = new MonitoringOperations(identity, new MonitoringApi(api), readiness);
  let epoch = identity.getSnapshot().epoch;
  const stopIsolation = identity.subscribe(() => {
    if (epoch !== identity.getSnapshot().epoch) {
      epoch = identity.getSnapshot().epoch;
      api.abortAll();
      proposals.clear();
      monitoring.clear();
      assistant.clear();
      query.clear();
    }
  });
  const router = createAppRouter();
  return {
    identity,
    api,
    query,
    proposals,
    monitoring,
    assistant,
    router,
    dispose() {
      api.abortAll();
      query.clear();
      proposals.clear();
      monitoring.clear();
      assistant.clear();
      router.dispose();
      stopIsolation();
      identity.clear();
    },
  };
}
export type Runtime = ReturnType<typeof createRuntime>;
