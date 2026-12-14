import { lazy, Suspense, useEffect } from 'react';
import { QueryClientProvider } from '@tanstack/react-query';
import {
  createBrowserRouter,
  createRoutesFromElements,
  RouterProvider,
  Navigate,
  Route,
} from 'react-router-dom';
import type { Runtime } from './runtime';
import { RuntimeContext, useIdentity } from './context';
import { Shell, NotFound } from './Shell';
import { Overview } from './Overview';
import { IdentityGate } from '../features/auth/Gate';
import { routeAccess } from '../features/auth/route-access';
import { PageSkeleton, PermissionDenied } from '../shared/ui/components';
const Settings = lazy(() => import('./Settings').then((module) => ({ default: module.Settings })));
const Connections = lazy(() =>
  import('../features/meta/Connections').then((module) => ({ default: module.Connections })),
);
const Campaigns = lazy(() =>
  import('../features/campaigns/Campaigns').then((module) => ({ default: module.Campaigns })),
);
const CampaignDetail = lazy(() =>
  import('../features/campaigns/Campaigns').then((module) => ({ default: module.CampaignDetail })),
);
const Preparation = lazy(() =>
  import('../features/proposals/Wizard').then((module) => ({ default: module.Wizard })),
);
const Proposals = lazy(() =>
  import('../features/proposals/Proposals').then((module) => ({ default: module.Proposals })),
);
const ProposalReview = lazy(() =>
  import('../features/proposals/Review').then((module) => ({ default: module.ProposalReview })),
);
const AnalyticsIndex = lazy(() =>
  import('../features/analytics/Analytics').then((module) => ({ default: module.AnalyticsIndex })),
);
const AnalyticsDetail = lazy(() =>
  import('../features/analytics/Analytics').then((module) => ({ default: module.AnalyticsDetail })),
);
const Assistant = lazy(() =>
  import('../features/assistant/Assistant').then((m) => ({ default: m.Assistant })),
);
const Notifications = lazy(() =>
  import('../features/notifications/Notifications').then((m) => ({ default: m.Notifications })),
);
const AdminControls = lazy(() =>
  import('../features/admin/Controls').then((m) => ({ default: m.AdminControls })),
);
function AdminGate() {
  const snapshot = useIdentity();
  return (
    <IdentityGate permission="ads.admin" context={routeAccess.admin}>
      {snapshot.session?.isPlatformAdmin ? <AdminControls /> : <PermissionDenied />}
    </IdentityGate>
  );
}
export function createAppRouter() {
  return createBrowserRouter(
    createRoutesFromElements(
      <Route element={<Shell />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<Overview />} />
        <Route path="/settings" element={<Settings />} />
        <Route
          path="/connections"
          element={
            <IdentityGate context={routeAccess.connections}>
              <Connections />
            </IdentityGate>
          }
        />
        <Route
          path="/campaigns"
          element={
            <IdentityGate context={routeAccess.campaigns}>
              <Campaigns />
            </IdentityGate>
          }
        />
        <Route
          path="/campaigns/new"
          element={
            <IdentityGate permission="ads.manage" context={routeAccess.preparation}>
              <Preparation />
            </IdentityGate>
          }
        />
        <Route
          path="/campaigns/:campaignId"
          element={
            <IdentityGate context={routeAccess.campaign}>
              <CampaignDetail />
            </IdentityGate>
          }
        />
        <Route
          path="/proposals/:draftId"
          element={
            <IdentityGate context={routeAccess.proposal}>
              <ProposalReview />
            </IdentityGate>
          }
        />
        <Route
          path="/proposals"
          element={
            <IdentityGate context={routeAccess.proposals}>
              <Proposals />
            </IdentityGate>
          }
        />
        <Route
          path="/proposals/:draftId/approval"
          element={
            <IdentityGate context={routeAccess.approval}>
              <ProposalReview screen="approval" />
            </IdentityGate>
          }
        />
        <Route
          path="/proposals/:draftId/publication"
          element={
            <IdentityGate context={routeAccess.publication}>
              <ProposalReview screen="publication" />
            </IdentityGate>
          }
        />
        <Route
          path="/analytics"
          element={
            <IdentityGate context={routeAccess.analytics}>
              <AnalyticsIndex />
            </IdentityGate>
          }
        />
        <Route
          path="/analytics/:campaignId"
          element={
            <IdentityGate context={routeAccess.report}>
              <AnalyticsDetail />
            </IdentityGate>
          }
        />
        <Route
          path="/assistant/:threadId?"
          element={
            <IdentityGate context={routeAccess.assistant}>
              <Assistant />
            </IdentityGate>
          }
        />
        <Route
          path="/notifications"
          element={
            <IdentityGate context={routeAccess.notifications}>
              <Notifications />
            </IdentityGate>
          }
        />
        <Route path="/admin" element={<AdminGate />} />
        <Route path="*" element={<NotFound />} />
      </Route>,
    ),
  );
}
export function App({ runtime }: { runtime: Runtime }) {
  useEffect(() => runtime.identity.start(), [runtime]);
  return (
    <QueryClientProvider client={runtime.query}>
      <RuntimeContext.Provider value={runtime}>
        <Suspense fallback={<PageSkeleton label="Opening workspace view" />}>
          <RouterProvider router={runtime.router} />
        </Suspense>
      </RuntimeContext.Provider>
    </QueryClientProvider>
  );
}
