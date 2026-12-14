import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { App } from './App';
import { createRuntime } from './runtime';
import { server } from '../test/server';
import { account, connection, connectionId, requestId, session, testHost } from '../test/fixtures';
function mount(path: string, host = testHost()) {
  window.history.replaceState({}, '', path);
  const runtime = createRuntime(host, 'http://api.local');
  render(<App runtime={runtime} />);
  return runtime;
}
it('boots into a useful setup state without inventing a login flow', async () => {
  window.history.replaceState({}, '', '/dashboard');
  render(<App runtime={createRuntime(undefined, 'http://api.local')} />);
  expect(await screen.findByText('Bring your platform session with you.')).toBeInTheDocument();
  expect(screen.queryByLabelText(/password/i)).not.toBeInTheDocument();
  expect(screen.getByRole('heading', { name: 'Your next move.' })).toBeInTheDocument();
});
it('shows real schema-bound account currency blockers and no FX conversion', async () => {
  server.use(
    http.get('http://api.local/meta/connections/ad-accounts', () =>
      HttpResponse.json([{ ...account, currency: 'USD' }]),
    ),
  );
  mount('/connections');
  expect(await screen.findByText('Currency isn’t supported')).toBeInTheDocument();
  expect(screen.getByText('USD')).toBeInTheDocument();
});
it('disconnects once with a confirmed 204 and refetches server state', async () => {
  let removed = false;
  let calls = 0;
  server.use(
    http.get('http://api.local/meta/connections', () =>
      HttpResponse.json(removed ? [{ ...connection, status: 'REVOKED' }] : [connection]),
    ),
    http.delete(`http://api.local/meta/connections/${connectionId}`, () => {
      removed = true;
      calls++;
      return new HttpResponse(null, { status: 204 });
    }),
  );
  mount('/connections');
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Disconnect' }));
  await user.click(screen.getByRole('button', { name: 'Confirm disconnect' }));
  expect(await screen.findByText('revoked')).toBeInTheDocument();
  expect(calls).toBe(1);
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
});
it('refetches when a failed disconnect response follows a committed local revocation', async () => {
  let removed = false;
  let calls = 0;
  server.use(
    http.get('http://api.local/meta/connections', () =>
      HttpResponse.json([{ ...connection, status: removed ? 'REVOKED' : 'CONNECTED' }]),
    ),
    http.delete(`http://api.local/meta/connections/${connectionId}`, () => {
      removed = true;
      calls++;
      return HttpResponse.json(
        {
          error: { code: 'DEPENDENCY_UNAVAILABLE', message: 'Unavailable', details: [] },
          request_id: requestId,
        },
        { status: 503 },
      );
    }),
  );
  mount('/connections');
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Disconnect' }));
  await user.click(screen.getByRole('button', { name: 'Confirm disconnect' }));
  expect(await screen.findByText('revoked')).toBeInTheDocument();
  expect(calls).toBe(1);
  expect(screen.getByRole('dialog')).toBeInTheDocument();
});
it('denies manual campaign-preparation routes for viewers', async () => {
  mount('/campaigns/new', testHost(session({ roles: ['ads_viewer'] })));
  expect(await screen.findByText('This space is restricted')).toBeInTheDocument();
});
it('does not grant platform admin UI to a seller admin', async () => {
  mount('/admin', testHost(session({ roles: ['ads_admin'], isPlatformAdmin: false })));
  expect(await screen.findByText('This space is restricted')).toBeInTheDocument();
  expect(screen.queryByRole('link', { name: 'Admin controls' })).not.toBeInTheDocument();
});
it('provides an explained setup dialog instead of a guessed OAuth redirect', async () => {
  mount('/connections');
  const user = userEvent.setup();
  await user.click(await screen.findByRole('button', { name: 'Connect an account' }));
  expect(screen.getByRole('dialog')).toHaveTextContent('Complete your platform connection');
  expect(screen.queryByRole('link', { name: /facebook/i })).not.toBeInTheDocument();
  await user.keyboard('{Escape}');
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
});
it('does not expose raw host errors or token material in an unavailable selector', async () => {
  mount('/campaigns/new');
  const user = userEvent.setup();
  await user.selectOptions(await screen.findByLabelText('Advertising account'), 'act_fixture');
  await user.click(screen.getByRole('button', { name: /Continue/ }));
  expect(
    await screen.findByText('Product and creative selection needs platform access'),
  ).toBeInTheDocument();
  expect(document.body.textContent).not.toContain('fixture-bearer');
});

it('keeps host creative selection product-scoped and falls back when approved media fails', async () => {
  const host = testHost();
  const productId = '66666666-6666-4666-8666-666666666666';
  host.catalog = {
    approvedMediaOrigins: ['https://media.example'],
    listProducts: async () => [
      {
        productId,
        title: 'Fixture product',
        availableUnits: null,
        grossMarginPct: null,
        thumbnailUrl: null,
      },
    ],
    listCreatives: async () => [
      {
        creativeId: '77777777-7777-4777-8777-777777777777',
        productId,
        title: 'Fixture creative',
        status: 'AVAILABLE',
        mediaUrl: 'https://media.example/creative.jpg',
      },
      {
        creativeId: '88888888-8888-4888-8888-888888888888',
        productId: '99999999-9999-4999-8999-999999999999',
        title: 'Other product creative',
        status: 'AVAILABLE',
        mediaUrl: null,
      },
    ],
  };
  mount('/campaigns/new', host);
  const user = userEvent.setup();
  await user.selectOptions(await screen.findByLabelText('Advertising account'), 'act_fixture');
  await user.click(screen.getByRole('button', { name: /Continue/ }));
  await user.click(await screen.findByRole('button', { name: /Fixture product/ }));
  const image = await screen.findByRole('img', { name: 'Creative preview: Fixture creative' });
  expect(screen.queryByText('Other product creative')).not.toBeInTheDocument();
  fireEvent.error(image);
  expect(screen.getByText('Preview unavailable')).toBeInTheDocument();
});
