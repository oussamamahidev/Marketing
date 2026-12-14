import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { App } from '../../app/App';
import { createRuntime } from '../../app/runtime';
import { testHost } from '../../test/fixtures';
import { notification, notificationId, nextNotificationId } from '../../test/assistantData';
import { campaign, campaignId } from '../../test/monitoringData';
import { server } from '../../test/server';
it('uses cursor/unread-only state, intentionally acknowledges with no body and refetches', async () => {
  const queries: URLSearchParams[] = [],
    writes: string[] = [];
  let read = false;
  server.use(
    http.get('http://api.local/api/v1/notifications', ({ request }) => {
      const params = new URL(request.url).searchParams;
      queries.push(params);
      const item = { ...notification, read_at: read ? '2026-10-12T00:00:00Z' : null };
      return HttpResponse.json({
        items:
          params.get('unread_only') === 'true' && read
            ? []
            : [params.has('cursor') ? { ...item, notification_id: nextNotificationId } : item],
        next_cursor: params.has('cursor') || read ? null : nextNotificationId,
      });
    }),
    http.post(
      `http://api.local/api/v1/notifications/${notificationId}/read`,
      async ({ request }) => {
        writes.push(await request.text());
        read = true;
        return HttpResponse.json({ ...notification, read_at: '2026-10-12T00:00:00Z' });
      },
    ),
  );
  window.history.replaceState({}, '', '/notifications');
  const runtime = createRuntime(testHost(), 'http://api.local');
  render(<App runtime={runtime} />);
  const user = userEvent.setup();
  expect(
    await screen.findByText('1 notifications loaded in this page · 1 unread in this page'),
  ).toBeInTheDocument();
  expect(
    screen.getByRole('link', { name: 'Notifications: unread records observed' }),
  ).toBeInTheDocument();
  expect(writes).toHaveLength(0);
  await user.click(screen.getByRole('button', { name: 'Next' }));
  await waitFor(() =>
    expect(queries.some((params) => params.get('cursor') === nextNotificationId)).toBe(true),
  );
  await user.click(screen.getByLabelText('Unread only'));
  await waitFor(() =>
    expect(new URLSearchParams(window.location.search).has('cursor')).toBe(false),
  );
  await user.click(await screen.findByRole('button', { name: 'Mark read' }));
  await waitFor(() => expect(writes).toEqual(['']));
  expect(
    await screen.findByRole('heading', { name: 'Nothing in this page needs your attention' }),
  ).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Notifications' })).toBeInTheDocument();
});
it('opens an allowlisted destination only after an explicit acknowledgment', async () => {
  let count = 0;
  server.use(
    http.get('http://api.local/api/v1/notifications', () =>
      HttpResponse.json({ items: [notification], next_cursor: null }),
    ),
    http.post(`http://api.local/api/v1/notifications/${notificationId}/read`, () => {
      count++;
      return HttpResponse.json({ ...notification, read_at: '2026-10-12T00:00:00Z' });
    }),
    http.get(`http://api.local/api/v1/campaigns/${campaignId}`, () => HttpResponse.json(campaign)),
    http.get(`http://api.local/api/v1/campaigns/${campaignId}/recommendations`, () =>
      HttpResponse.json({ items: [], next_cursor: null }),
    ),
    http.get(`http://api.local/api/v1/analytics/campaigns/${campaignId}`, () =>
      HttpResponse.json({}, { status: 404 }),
    ),
  );
  window.history.replaceState({}, '', '/notifications');
  render(<App runtime={createRuntime(testHost(), 'http://api.local')} />);
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Open related resource' }));
  await waitFor(() => expect(window.location.pathname).toBe(`/campaigns/${campaignId}`));
  expect(count).toBe(1);
});
it('does not give the global-disabled notification a target or call admin endpoints for a seller', async () => {
  let admin = 0;
  server.use(
    http.get('http://api.local/api/v1/notifications', () =>
      HttpResponse.json({
        items: [
          {
            ...notification,
            kind: 'ADMIN_DISABLED_WRITES',
            object_id: null,
            message: '<script>malicious()</script>',
          },
        ],
        next_cursor: null,
      }),
    ),
    http.get('http://api.local/api/v1/admin/meta-write-control', () => {
      admin++;
      return HttpResponse.json({});
    }),
  );
  window.history.replaceState({}, '', '/notifications');
  render(<App runtime={createRuntime(testHost(), 'http://api.local')} />);
  expect(await screen.findByText('<script>malicious()</script>')).toBeInTheDocument();
  expect(document.querySelector('script')).toBeNull();
  expect(screen.queryByRole('button', { name: 'Open related resource' })).not.toBeInTheDocument();
  expect(admin).toBe(0);
});

it('suspends notification polling while the document is hidden', async () => {
  const original = Object.getOwnPropertyDescriptor(document, 'visibilityState');
  window.history.replaceState({}, '', '/notifications');
  const runtime = createRuntime(testHost(), 'http://api.local');
  render(<App runtime={runtime} />);
  await screen.findByRole('heading', { name: 'Nothing in this page needs your attention' });
  Object.defineProperty(document, 'visibilityState', { configurable: true, value: 'hidden' });
  try {
    await act(async () => {
      document.dispatchEvent(new Event('visibilitychange'));
    });
    const queries = runtime.query
      .getQueryCache()
      .findAll({ predicate: (query) => query.queryKey.includes('notifications') });
    expect(queries.length).toBeGreaterThan(0);
    for (const query of queries)
      expect((query.options as { refetchInterval?: unknown }).refetchInterval).toBe(false);
  } finally {
    if (original) Object.defineProperty(document, 'visibilityState', original);
    else delete (document as unknown as { visibilityState?: string }).visibilityState;
  }
});
