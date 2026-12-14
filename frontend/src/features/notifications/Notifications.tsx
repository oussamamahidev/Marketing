import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Bell, Check, ClipboardCheck, Package, ShieldAlert, Sparkles, Unplug } from 'lucide-react';
import { useRuntime, useScope } from '../../app/context';
import { ApiError } from '../../shared/api/errors';
import { uuid } from '../../shared/api/schemas';
import { CursorControls, useCursor } from '../../shared/ui/CursorControls';
import { EmptyState, ErrorState, PageHeader, PageSkeleton } from '../../shared/ui/components';
import { useNotifications } from './queries';
import { notificationSchema, notificationTarget, type Notification } from './contracts';
const icons = {
  CONNECTION_EXPIRED: Unplug,
  PUBLICATION_SUCCEEDED: ClipboardCheck,
  PUBLICATION_FAILED: ShieldAlert,
  STOCK_RISK: Package,
  RECOMMENDATION_AVAILABLE: Sparkles,
  ADMIN_DISABLED_WRITES: ShieldAlert,
};
export function Notifications() {
  const [params, setParams] = useSearchParams();
  const navigation = useCursor();
  const unread = params.get('unread_only') === 'true';
  const valid = !navigation.cursor || uuid.safeParse(navigation.cursor).success;
  const feed = useNotifications(unread, navigation.cursor);
  const { api, query, identity } = useRuntime(),
    scope = useScope(),
    navigate = useNavigate();
  const [error, setError] = useState<unknown>();
  const acknowledge = useMutation({
    mutationFn: async ({ item, open }: { item: Notification; open: boolean }) => {
      const epoch = identity.getSnapshot().epoch;
      const fresh = await api.request(`/api/v1/notifications/${item.notification_id}/read`, {
        method: 'POST',
        schema: notificationSchema,
      });
      if (!identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
      if (fresh.notification_id !== item.notification_id || fresh.read_at === null)
        throw new ApiError('INVALID_RESPONSE');
      await query.invalidateQueries({ queryKey: [...scope, 'notifications'] });
      if (!identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
      const target = notificationTarget(fresh);
      if (open && target) await navigate(target);
    },
    onError: (failure) => setError(failure),
  });
  function act(item: Notification, open: boolean) {
    setError(undefined);
    if (!acknowledge.isPending) acknowledge.mutate({ item, open });
  }
  return (
    <>
      <PageHeader
        eyebrow="Your attention, in order"
        title="The things worth your attention."
        description="A chronological feed from your current seller workspace. Counts describe this page only."
      />
      <section className="surface notification-paper">
        <div className="section-heading">
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={unread}
              onChange={(event) => {
                const next = new URLSearchParams(params);
                next.delete('cursor');
                if (event.target.checked) next.set('unread_only', 'true');
                else next.delete('unread_only');
                setParams(next, { flushSync: true });
              }}
            />
            Unread only
          </label>
          <button
            className="text-button"
            disabled={feed.isFetching || !valid}
            onClick={() => {
              void feed.refetch();
            }}
          >
            Refresh feed
          </button>
        </div>
        {error !== undefined && <ErrorState error={error} />}
        {!valid ? (
          <EmptyState
            title="This page reference is unavailable"
            action={
              <button className="button button-secondary" onClick={navigation.first}>
                Open first page
              </button>
            }
          >
            No request with this invalid cursor was sent.
          </EmptyState>
        ) : feed.isPending ? (
          <PageSkeleton label="Loading notifications" />
        ) : feed.isError ? (
          <ErrorState
            error={feed.error}
            retry={() => {
              void feed.refetch();
            }}
          />
        ) : (
          <>
            <p className="fine-print">
              {feed.data.items.length} notifications loaded in this page ·{' '}
              {feed.data.items.filter((item) => item.read_at === null).length} unread in this page
            </p>
            {!feed.data.items.length ? (
              <EmptyState icon={<Bell />} title="Nothing in this page needs your attention">
                New notifications appear here when the backend records them. An empty page has no
                unread total to report.
              </EmptyState>
            ) : (
              <ol className="notification-feed">
                {feed.data.items.map((item) => {
                  const Icon = icons[item.kind],
                    target = notificationTarget(item);
                  return (
                    <li
                      key={item.notification_id}
                      className={item.read_at === null ? 'notification-unread' : ''}
                    >
                      <span className="notification-kind" aria-hidden="true">
                        <Icon size={21} />
                      </span>
                      <div className="notification-copy">
                        <span className="eyebrow">
                          {item.kind.replaceAll('_', ' ').toLowerCase()}
                        </span>
                        <p>{item.message}</p>
                        <time dateTime={item.created_at} title={item.created_at}>
                          {new Date(item.created_at).toLocaleString(undefined, { timeZone: 'UTC' })}{' '}
                          UTC
                        </time>
                        <small>{item.read_at === null ? 'Unread' : 'Acknowledged'}</small>
                      </div>
                      <div className="notification-actions">
                        {target && (
                          <button
                            className="button button-secondary"
                            disabled={acknowledge.isPending}
                            onClick={() => act(item, true)}
                          >
                            Open related resource
                          </button>
                        )}
                        {item.read_at === null && (
                          <button
                            className="text-button"
                            disabled={acknowledge.isPending}
                            onClick={() => act(item, false)}
                          >
                            <Check size={15} />
                            Mark read
                          </button>
                        )}
                      </div>
                    </li>
                  );
                })}
              </ol>
            )}
            <CursorControls
              navigation={navigation}
              next={feed.data.next_cursor}
              pending={feed.isFetching}
              label="Notification"
            />
          </>
        )}
      </section>
    </>
  );
}
