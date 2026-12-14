import { useEffect, useRef, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { z } from '../../shared/api/validation-policy';
import { ShieldAlert, ShieldCheck } from 'lucide-react';
import { useIdentity, useRuntime, useScope } from '../../app/context';
import { ApiError } from '../../shared/api/errors';
import {
  ConfirmDialog,
  ErrorState,
  Notice,
  PageHeader,
  PageSkeleton,
  StatusBadge,
} from '../../shared/ui/components';
export const controlSchema = z.object({
  disabled: z.boolean(),
  version: z.number().int().positive().safe(),
  updated_at: z.string().datetime({ offset: true }),
});
export function AdminControls() {
  const { api, identity } = useRuntime(),
    snapshot = useIdentity(),
    scope = useScope();
  const control = useQuery({
    queryKey: [...scope, 'admin-write-control'],
    enabled:
      snapshot.phase === 'authenticated' &&
      !!snapshot.session?.isPlatformAdmin &&
      identity.has('ads.admin'),
    queryFn: ({ signal }) =>
      api.request('/api/v1/admin/meta-write-control', { schema: controlSchema, signal }),
  });
  const [review, setReview] = useState<{ disabled: boolean; version: number }>();
  const [busy, setBusy] = useState(false),
    [error, setError] = useState<unknown>(),
    [message, setMessage] = useState('');
  const mounted = useRef(true),
    inFlight = useRef(false);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  async function confirm() {
    if (!review || inFlight.current) return;
    inFlight.current = true;
    const epoch = identity.getSnapshot().epoch;
    setBusy(true);
    setError(undefined);
    setMessage('');
    try {
      if (!identity.getSnapshot().session?.isPlatformAdmin || !identity.has('ads.admin'))
        throw new ApiError('FORBIDDEN', 403);
      await api.request('/api/v1/admin/meta-write-control', {
        method: 'PUT',
        body: { disabled: review.disabled, expected_version: review.version },
        schema: controlSchema,
      });
      if (!identity.isCurrent(epoch) || !mounted.current) return;
      setReview(undefined);
      await control.refetch();
      if (identity.isCurrent(epoch) && mounted.current)
        setMessage('The authoritative global control state was refreshed.');
    } catch (failure) {
      if (!identity.isCurrent(epoch) || !mounted.current) return;
      setReview(undefined);
      setError(failure);
      await control.refetch();
      if (identity.isCurrent(epoch) && mounted.current)
        setMessage(
          failure instanceof ApiError && failure.status === 409
            ? 'The version changed. Review the fresh state and confirm a new action; nothing was automatically reapplied.'
            : 'The update outcome is not confirmed. Review the fresh global state before another action.',
        );
    } finally {
      inFlight.current = false;
      if (identity.isCurrent(epoch) && mounted.current) setBusy(false);
    }
  }
  return (
    <>
      <PageHeader
        eyebrow="Restricted / Platform administration"
        title="Control, with clear boundaries."
        description="This global control affects Meta write admission across sellers. It requires platform-admin authority and ads.admin."
      />
      <section className="surface admin-control-paper">
        {control.isPending ? (
          <PageSkeleton label="Loading global write control" />
        ) : control.isError ? (
          <ErrorState
            error={control.error}
            retry={() => {
              void control.refetch();
            }}
          />
        ) : (
          <>
            <div className="section-heading">
              <h2>
                <ShieldCheck size={23} />
                Meta write admission
              </h2>
              <StatusBadge
                namespace="Global Meta writes"
                value={control.data.disabled ? 'DISABLED' : 'ENABLED'}
              />
            </div>
            <p className="admin-impact">
              {control.data.disabled
                ? 'New Meta writes are blocked globally.'
                : 'The global barrier permits eligible Meta writes.'}
            </p>
            <dl className="fact-list">
              <div>
                <dt>Current version</dt>
                <dd>{control.data.version}</dd>
              </div>
              <div>
                <dt>Last updated</dt>
                <dd>
                  <time dateTime={control.data.updated_at}>{control.data.updated_at}</time>
                </dd>
              </div>
            </dl>
            <Notice title="Allowing Meta writes does not authorize an ad action" kind="warning">
              Provider readiness, deterministic policy and each action’s approval still apply. This
              switch does not resolve missing integrations or start a campaign.
            </Notice>
            <div className="studio-actions">
              <button
                className={`button ${control.data.disabled ? 'button-secondary' : 'button-danger'}`}
                disabled={busy || control.isFetching}
                onClick={() => {
                  setError(undefined);
                  setMessage('');
                  setReview({ disabled: !control.data.disabled, version: control.data.version });
                }}
              >
                <ShieldAlert size={17} />
                {control.data.disabled
                  ? 'Review enabling Meta writes'
                  : 'Review disabling Meta writes'}
              </button>
              <button
                className="text-button"
                disabled={busy || control.isFetching}
                onClick={() => {
                  void control.refetch();
                }}
              >
                Refresh current control
              </button>
            </div>
          </>
        )}
        {error !== undefined && <ErrorState error={error} />}
        {message && (
          <p role="status" className="fine-print">
            {message}
          </p>
        )}
      </section>
      <ConfirmDialog
        open={!!review}
        onOpenChange={(open) => {
          if (!open && !busy) setReview(undefined);
        }}
        title={review?.disabled ? 'Disable Meta writes globally?' : 'Enable Meta writes globally?'}
        description="This is a global admission change across sellers. Review the impact and recorded version before confirming."
        footer={
          <>
            <button
              className="button button-secondary"
              disabled={busy}
              onClick={() => setReview(undefined)}
            >
              Keep current control
            </button>
            <button
              className={`button ${review?.disabled ? 'button-danger' : 'button-primary'}`}
              disabled={busy}
              onClick={() => {
                void confirm();
              }}
            >
              {busy
                ? 'Waiting for control response'
                : review?.disabled
                  ? 'Confirm global disable'
                  : 'Confirm global enable'}
            </button>
          </>
        }
      >
        <dl className="fact-list">
          <div>
            <dt>Expected version</dt>
            <dd>{review?.version}</dd>
          </div>
          <div>
            <dt>Impact</dt>
            <dd>
              {review?.disabled
                ? 'Block new Meta writes for all sellers; committed work may still require reconciliation.'
                : 'Permit eligible writes through this barrier; per-action approval, provider and policy requirements still apply.'}
            </dd>
          </div>
        </dl>
      </ConfirmDialog>
    </>
  );
}
