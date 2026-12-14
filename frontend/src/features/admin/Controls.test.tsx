import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { App } from '../../app/App';
import { createRuntime } from '../../app/runtime';
import { session, testHost, requestId } from '../../test/fixtures';
import { server } from '../../test/server';
it.each([
  { roles: ['ads_admin'] as const, isPlatformAdmin: false },
  { roles: ['ads_viewer'] as const, isPlatformAdmin: true },
])('requires flag and permission before any admin GET (%j)', async (options) => {
  let calls = 0;
  server.use(
    http.get('http://api.local/api/v1/admin/meta-write-control', () => {
      calls++;
      return HttpResponse.json({});
    }),
  );
  window.history.replaceState({}, '', '/admin');
  render(
    <App
      runtime={createRuntime(
        testHost(session({ roles: [...options.roles], isPlatformAdmin: options.isPlatformAdmin })),
        'http://api.local',
      )}
    />,
  );
  expect(
    await screen.findByRole('heading', { name: 'This space is restricted' }),
  ).toBeInTheDocument();
  expect(calls).toBe(0);
});
it('stale 409 fetches fresh state and needs a new explicit confirmation; no optimistic toggle', async () => {
  const writes: unknown[] = [];
  let reads = 0,
    version = 1,
    disabled = true;
  server.use(
    http.get('http://api.local/api/v1/admin/meta-write-control', () => {
      reads++;
      return HttpResponse.json({ disabled, version, updated_at: '2026-10-12T00:00:00Z' });
    }),
    http.put('http://api.local/api/v1/admin/meta-write-control', async ({ request }) => {
      writes.push(await request.json());
      if (writes.length === 1) {
        version = 3;
        return HttpResponse.json(
          {
            error: { code: 'STATE_CONFLICT', message: 'Changed', details: [] },
            request_id: requestId,
          },
          { status: 409 },
        );
      }
      version++;
      disabled = false;
      return HttpResponse.json({ disabled, version, updated_at: '2026-10-12T00:01:00Z' });
    }),
  );
  window.history.replaceState({}, '', '/admin');
  render(
    <App
      runtime={createRuntime(
        testHost(session({ roles: ['ads_admin'], isPlatformAdmin: true })),
        'http://api.local',
      )}
    />,
  );
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Review enabling Meta writes' }));
  expect(screen.getByRole('dialog')).toHaveTextContent('Expected version');
  expect(writes).toHaveLength(0);
  await user.click(screen.getByRole('button', { name: 'Confirm global enable' }));
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  expect(writes).toEqual([{ disabled: false, expected_version: 1 }]);
  expect(reads).toBeGreaterThanOrEqual(2);
  expect(screen.getByText(/The version changed. Review the fresh state/)).toBeInTheDocument();
  expect(screen.getByLabelText('Global Meta writes: disabled')).toBeInTheDocument();
  await user.click(screen.getByRole('button', { name: 'Review enabling Meta writes' }));
  expect(screen.getByRole('dialog')).toHaveTextContent('3');
  await user.click(screen.getByRole('button', { name: 'Confirm global enable' }));
  expect(await screen.findByLabelText('Global Meta writes: enabled')).toBeInTheDocument();
  expect(writes).toEqual([
    { disabled: false, expected_version: 1 },
    { disabled: false, expected_version: 3 },
  ]);
});
