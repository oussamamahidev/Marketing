import { useEffect, useRef, useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { z } from '../../shared/api/validation-policy';
import { ArrowRight, CheckCircle2, Link2, Plus, ShieldCheck, Unplug } from 'lucide-react';
import { useDisplayLocale, useIdentity, useRuntime } from '../../app/context';
import { useConnections, useAdAccounts } from './queries';
import {
  ConfirmDialog,
  EmptyState,
  ErrorState,
  Notice,
  PageHeader,
  PageSkeleton,
  StatusBadge,
  Toast,
} from '../../shared/ui/components';
import type { Connection } from '../../shared/api/schemas';
import { formatDate, shortId } from '../../shared/ui/format';

export function Connections() {
  const locale = useDisplayLocale();
  const { api, identity, query } = useRuntime();
  const snapshot = useIdentity();
  const connections = useConnections();
  const accounts = useAdAccounts();
  const [selected, setSelected] = useState<Connection | null>(null);
  const [setup, setSetup] = useState(false);
  const [toast, setToast] = useState('');
  const [starting, setStarting] = useState(false);
  const [startError, setStartError] = useState<unknown>(null);
  const launch = useRef<AbortController | null>(null);
  useEffect(
    () => () => {
      launch.current?.abort();
    },
    [],
  );
  const mayManage = identity.has('ads.manage');
  const oauth = identity.host?.metaOAuth;
  const canStart =
    mayManage &&
    !!snapshot.session?.sessionId &&
    !!oauth &&
    oauth.scopes.length > 0 &&
    oauth.scopes.every((scope) => scope.trim());
  const disconnect = useMutation({
    mutationFn: (connectionId: string) =>
      api.request(`/meta/connections/${encodeURIComponent(connectionId)}`, {
        method: 'DELETE',
        schema: z.undefined(),
      }),
  });
  async function confirmDisconnect() {
    if (!selected) return;
    const epoch = snapshot.epoch;
    try {
      await disconnect.mutateAsync(selected.connection_id);
      if (identity.isCurrent(epoch)) {
        setSelected(null);
        setToast('Connection revoked. Account information is being refreshed.');
      }
    } catch {
      /* Render only the canonical error, never a raw provider response. */
    } finally {
      if (identity.isCurrent(epoch)) {
        await query.invalidateQueries({ predicate: (q) => q.queryKey.includes('meta') });
      }
    }
  }
  async function startConnection() {
    if (!canStart || !oauth || !snapshot.session?.sessionId) return;
    const epoch = snapshot.epoch;
    const controller = new AbortController();
    launch.current = controller;
    setStarting(true);
    setStartError(null);
    try {
      const result = await api.request('/meta/connections/start', {
        method: 'POST',
        schema: z.object({ connection_id: z.string().uuid(), state: z.string().min(1) }),
        signal: controller.signal,
        body: { session_id: snapshot.session.sessionId, scopes: oauth.scopes },
      });
      if (!identity.isCurrent(epoch)) return;
      await oauth.launchAuthorization({
        connectionId: result.connection_id,
        state: result.state,
        signal: controller.signal,
      });
      if (identity.isCurrent(epoch))
        setToast(
          'Authorization was handed to your platform. Refresh connections after completing it.',
        );
    } catch (error) {
      if (identity.isCurrent(epoch)) setStartError(error);
    } finally {
      if (identity.isCurrent(epoch)) {
        setStarting(false);
        await query.invalidateQueries({ predicate: (q) => q.queryKey.includes('meta') });
      }
    }
  }
  return (
    <>
      <PageHeader
        eyebrow="Your bridge to Meta"
        title="Connected, with care."
        description="Review access, expiry and account currency before planning a campaign."
        action={
          mayManage ? (
            <button
              className="button button-primary"
              disabled={starting}
              onClick={() => {
                if (canStart) void startConnection();
                else setSetup(true);
              }}
            >
              <Plus size={17} />
              {starting ? 'Handing over…' : 'Connect an account'}
            </button>
          ) : undefined
        }
      />
      <div className="connection-intro">
        <span className="intro-icon">
          <ShieldCheck size={23} />
        </span>
        <p>
          Your advertising credentials stay with the protected backend. This workspace shows
          connection summaries and authorized ad accounts.
        </p>
        <span className="intro-note">MAD currency required</span>
      </div>
      {startError != null && <ErrorState error={startError} />}
      <section className="surface section-gap">
        <div className="section-heading">
          <h2>Meta connections</h2>
          <button
            className="text-button"
            onClick={() => {
              void connections.refetch();
            }}
          >
            Refresh status
          </button>
        </div>
        {connections.isPending ? (
          <PageSkeleton label="Loading connection summaries" />
        ) : connections.isError ? (
          <ErrorState
            error={connections.error}
            retry={() => {
              void connections.refetch();
            }}
          />
        ) : !connections.data?.length ? (
          <EmptyState
            icon={<Link2 />}
            title="Your connections will live here"
            action={
              mayManage ? (
                <button className="text-button" onClick={() => setSetup(true)}>
                  Review connection setup <ArrowRight size={15} />
                </button>
              ) : undefined
            }
          >
            No connection summaries are currently available for your seller.
          </EmptyState>
        ) : (
          <div className="connection-list">
            {connections.data.map((connection) => (
              <article key={connection.connection_id} className="connection-row">
                <div className="connection-row-main">
                  <span className="connection-glyph" aria-hidden="true">
                    <Link2 size={20} />
                  </span>
                  <div>
                    <h3>Meta connection {shortId(connection.connection_id)}</h3>
                    <p>Created {formatDate(connection.created_at, locale)} · UTC</p>
                  </div>
                </div>
                <StatusBadge value={connection.status} namespace="Meta connection" />
                <div className="connection-meta">
                  <span>
                    {connection.expires_at
                      ? `Expires ${formatDate(connection.expires_at, locale)} · UTC`
                      : 'Expiry not supplied'}
                  </span>
                  <span>
                    {connection.scopes.length
                      ? connection.scopes.join(' · ')
                      : 'No scopes reported'}
                  </span>
                </div>
                {mayManage && connection.status !== 'REVOKED' && (
                  <button
                    className="text-button danger-text"
                    onClick={() => {
                      disconnect.reset();
                      setSelected(connection);
                    }}
                  >
                    <Unplug size={15} />
                    Disconnect
                  </button>
                )}
              </article>
            ))}
          </div>
        )}
      </section>
      <section className="surface section-gap">
        <div className="section-heading">
          <h2>Available ad accounts</h2>
          <span className="muted">Access is checked by the backend</span>
        </div>
        {accounts.isPending ? (
          <PageSkeleton label="Loading available ad accounts" />
        ) : accounts.isError ? (
          <ErrorState
            error={accounts.error}
            retry={() => {
              void accounts.refetch();
            }}
          />
        ) : !accounts.data?.length ? (
          <EmptyState icon={<MegaphoneAccount />} title="No ad accounts available">
            Account access depends on a completed connection and the configured Meta integration.
          </EmptyState>
        ) : (
          <div className="account-grid">
            {accounts.data.map((account) => (
              <article className="ad-account" key={account.external_account_id}>
                <div>
                  <span className="eyebrow">Meta ad account</span>
                  <h3>{account.name || account.external_account_id}</h3>
                  <p className="muted account-id">{account.external_account_id}</p>
                </div>
                <dl className="account-facts">
                  <div>
                    <dt>Currency</dt>
                    <dd>{account.currency}</dd>
                  </div>
                  <div>
                    <dt>Provider state</dt>
                    <dd>{account.is_active ? 'Active account' : 'Inactive account'}</dd>
                  </div>
                </dl>
                {account.currency !== 'MAD' ? (
                  <Notice kind="warning" title="Currency isn’t supported">
                    This account cannot be used for MAD publication. No currency conversion is
                    performed.
                  </Notice>
                ) : !account.is_active ? (
                  <Notice kind="warning" title="Account is inactive">
                    An active account is required before proceeding.
                  </Notice>
                ) : (
                  <span className="account-compatible">
                    <CheckCircle2 size={15} />
                    MAD currency matches
                  </span>
                )}
              </article>
            ))}
          </div>
        )}
      </section>
      <p className="fine-print">
        Accounts are returned as an authorized list. The API does not provide an
        account-to-connection grouping.
      </p>
      <ConfirmDialog
        open={setup}
        onOpenChange={setSetup}
        title="Complete your platform connection"
        description="A secure authorization handoff is required before a new connection can be completed."
        footer={
          <button className="button button-secondary" onClick={() => setSetup(false)}>
            Got it
          </button>
        }
      >
        <p>
          Your platform administrator needs to connect the existing identity session and Meta
          authorization flow to this workspace. Listing and disconnecting existing connections
          remain available with the appropriate permission.
        </p>
      </ConfirmDialog>
      <ConfirmDialog
        open={selected !== null}
        onOpenChange={(open) => {
          if (!open && !disconnect.isPending) setSelected(null);
        }}
        title="Disconnect this Meta connection?"
        description="The backend will revoke local access. Any already-submitted external action may still need a status check."
        footer={
          <>
            <button
              className="button button-secondary"
              disabled={disconnect.isPending}
              onClick={() => setSelected(null)}
            >
              Keep connection
            </button>
            <button
              className="button button-danger"
              disabled={disconnect.isPending}
              onClick={() => {
                void confirmDisconnect();
              }}
            >
              {disconnect.isPending ? 'Disconnecting…' : 'Confirm disconnect'}
            </button>
          </>
        }
      >
        <p>Connection {selected ? shortId(selected.connection_id) : ''}</p>
        {disconnect.isError && <ErrorState error={disconnect.error} />}
      </ConfirmDialog>
      {toast && <Toast message={toast} onDismiss={() => setToast('')} />}
    </>
  );
}
function MegaphoneAccount() {
  return <Link2 size={23} />;
}
