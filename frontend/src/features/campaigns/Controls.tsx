import { useState, useSyncExternalStore } from 'react';
import { useRuntime } from '../../app/context';
import { ConfirmDialog, ErrorState, Notice } from '../../shared/ui/components';
import type { Campaign } from '../../shared/api/schemas';
export function CampaignControls({
  campaign,
  refresh,
}: {
  campaign: Campaign;
  refresh: () => Promise<unknown>;
}) {
  const { monitoring, identity } = useRuntime();
  const state = useSyncExternalStore(monitoring.subscribe, monitoring.getSnapshot);
  const operation = state.actions.get(campaign.campaign_id);
  const [action, setAction] = useState<'PAUSE' | 'RESUME'>(),
    [error, setError] = useState<unknown>();
  const unresolved =
    !!operation && ['sending', 'unknown', 'pending', 'failed'].includes(operation.phase);
  const eligible =
    ['ACTIVE', 'PAUSED', 'PUBLISHED'].includes(campaign.status) && !campaign.upstream_state_warning;
  async function confirm() {
    if (!action) return;
    setError(undefined);
    try {
      await monitoring.action(campaign.campaign_id, action);
    } catch (failure) {
      setError(failure);
    } finally {
      setAction(undefined);
      await monitoring.observe(campaign.campaign_id).catch(() => {});
      await refresh();
    }
  }
  return (
    <section className="surface campaign-control section-gap">
      <h2>Changes deserve intention.</h2>
      <p>Pause and resume are separate confirmed operations. Resume may start advertising spend.</p>
      {!monitoring.readiness.operations && (
        <Notice title="Live campaign changes are unavailable" kind="warning">
          Verified backend mutation/recovery safeguards and live integration evidence are required.
          Current campaign reads remain available.
        </Notice>
      )}
      <div className="studio-actions">
        <button
          className="button button-secondary"
          disabled={
            !monitoring.readiness.operations ||
            !identity.has('ads.manage') ||
            !eligible ||
            unresolved
          }
          onClick={() => setAction('PAUSE')}
        >
          Pause campaign
        </button>
        <button
          className="button button-primary"
          disabled={
            !monitoring.readiness.operations ||
            !identity.has('ads.manage') ||
            !eligible ||
            unresolved
          }
          onClick={() => setAction('RESUME')}
        >
          Resume campaign
        </button>
        <button
          className="text-link"
          onClick={() => {
            void refresh();
          }}
        >
          Refresh campaign state
        </button>
      </div>
      {operation && (
        <p className="fine-print">
          Operation reference: {operation.reference} · {operation.phase}
        </p>
      )}
      {operation?.result && (
        <p>
          Server response:{' '}
          {operation.result.changed ? 'A change was reported' : 'No new change was reported'}.
          Local: {operation.result.campaign.status}; external:{' '}
          {operation.result.campaign.external_status ?? 'not reported'}.
        </p>
      )}
      {unresolved && (
        <Notice title="Campaign action is unresolved" kind="warning">
          Another write is blocked. Available campaign reads cannot erase an unknown action or a
          local reconciliation-required condition.
        </Notice>
      )}
      {!!error && <ErrorState error={error} />}
      <ConfirmDialog
        open={!!action}
        onOpenChange={(open) => {
          if (!open) setAction(undefined);
        }}
        title={action === 'RESUME' ? 'Resume and potentially start spend?' : 'Pause this campaign?'}
        description="The backend revalidates authorization, policy and provider state. No optimistic status update is made."
        footer={
          <>
            <button className="button button-secondary" onClick={() => setAction(undefined)}>
              Cancel
            </button>
            <button
              className="button button-primary"
              disabled={operation?.phase === 'sending'}
              onClick={() => {
                void confirm();
              }}
            >
              Confirm {action?.toLowerCase()}
            </button>
          </>
        }
      >
        <dl className="fact-list">
          <div>
            <dt>Campaign</dt>
            <dd>{campaign.campaign_id}</dd>
          </div>
          <div>
            <dt>Account</dt>
            <dd>{campaign.ad_account_id}</dd>
          </div>
          <div>
            <dt>Local / external</dt>
            <dd>
              {campaign.status} / {campaign.external_status ?? 'not reported'}
            </dd>
          </div>
        </dl>
      </ConfirmDialog>
    </section>
  );
}
