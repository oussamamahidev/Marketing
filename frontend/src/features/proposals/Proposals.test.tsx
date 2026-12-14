import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { it, expect } from 'vitest';
import { http, HttpResponse } from 'msw';
import { App } from '../../app/App';
import { createRuntime } from '../../app/runtime';
import { server } from '../../test/server';
import {
  base,
  baseOf,
  catalogHost,
  draftId,
  generated,
  input,
  workflow,
} from '../../test/proposalFixtures';
import { session, testHost } from '../../test/fixtures';
function mount(path = '/campaigns/new', enabled = false, host = catalogHost()) {
  window.history.replaceState({}, '', path);
  const runtime = createRuntime(host, 'http://api.local', {
    generation: enabled,
    publication: enabled,
  });
  render(<App runtime={runtime} />);
  return runtime;
}
async function direction() {
  const user = userEvent.setup();
  await user.selectOptions(await screen.findByLabelText('Advertising account'), 'act_fixture');
  await user.click(screen.getByRole('button', { name: /Continue/ }));
  await user.click(await screen.findByRole('button', { name: /Authorized fixture product/ }));
  await user.click(await screen.findByRole('button', { name: 'Choose creative' }));
  await user.click(screen.getByRole('button', { name: /Continue/ }));
  await user.type(screen.getByLabelText('Daily budget (MAD)'), '75.00');
  return user;
}
it('collects authorized input but keeps deployed paid AI unavailable', async () => {
  mount();
  await direction();
  expect(screen.getByRole('button', { name: 'Generate proposal' })).toBeDisabled();
  expect(screen.getByText('AI generation is awaiting readiness')).toBeInTheDocument();
});
it('generates directly and displays changed server budget, targeting and objective', async () => {
  const harness = workflow();
  mount('/campaigns/new', true);
  const user = await direction();
  await user.type(screen.getByLabelText('Seller instructions'), input.instructions);
  await user.click(screen.getByRole('button', { name: 'Generate proposal' }));
  expect(
    await screen.findByRole('heading', { name: generated.ai_proposal.headline }),
  ).toBeInTheDocument();
  expect(screen.getAllByText(/90\.00/).length).toBeGreaterThan(0);
  expect(screen.getByText('MA, Casablanca')).toBeInTheDocument();
  expect(screen.getByText(generated.ai_proposal.explanation)).toBeInTheDocument();
  expect(harness.calls).toHaveLength(1);
  expect(JSON.parse(harness.calls[0]!.body)).toEqual(input);
});
it('warns about dirty navigation and requires an explicit leave decision', async () => {
  mount();
  const user = userEvent.setup();
  await user.selectOptions(await screen.findByLabelText('Advertising account'), 'act_fixture');
  await user.click(screen.getByRole('link', { name: 'Proposals' }));
  expect(screen.getByRole('dialog')).toHaveTextContent('Leave this unsaved input?');
  await user.click(screen.getByRole('button', { name: 'Keep working' }));
  expect(screen.getByLabelText('Advertising account')).toHaveValue('act_fixture');
  server.use(http.get(base, () => HttpResponse.json([])));
  await user.click(screen.getByRole('link', { name: 'Proposals' }));
  await user.click(screen.getByRole('button', { name: 'Leave this page' }));
  expect(
    await screen.findByRole('heading', { name: 'Ideas worth reviewing.' }),
  ).toBeInTheDocument();
});
it('shows unavailable full review on a direct or refreshed base-only read', async () => {
  workflow();
  mount(`/proposals/${draftId}/approval?approval_id=${draftId}`, true);
  expect(await screen.findByText('Full proposal review unavailable')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Approve this proposal' })).toBeDisabled();
  expect(
    screen.queryByRole('heading', { name: generated.ai_proposal.headline }),
  ).not.toBeInTheDocument();
});
it('does not grant approval to a manager who requested it', async () => {
  workflow();
  const runtime = mount(
    `/proposals/${draftId}/approval`,
    true,
    testHost(session({ roles: ['ads_manager'] })),
  );
  await screen.findByText('Full proposal review unavailable');
  await act(async () => {
    await runtime.proposals.generate(input);
    await runtime.proposals.requestApproval(draftId);
  });
  expect(await screen.findByText('Approval permission is required')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Approve this proposal' })).toBeDisabled();
});
it('requests, confirms and decides with the full content and version-offset metadata', async () => {
  workflow();
  mount('/campaigns/new', true);
  const user = await direction();
  await user.click(screen.getByRole('button', { name: 'Generate proposal' }));
  await screen.findByRole('heading', { name: generated.ai_proposal.headline });
  await user.click(screen.getByRole('button', { name: 'Request approval' }));
  expect(screen.getByRole('dialog')).toHaveTextContent('act_fixture');
  await user.click(screen.getByRole('button', { name: 'Confirm approval request' }));
  expect(
    await screen.findByRole('heading', { name: 'A deliberate decision.' }),
  ).toBeInTheDocument();
  await waitFor(() =>
    expect(screen.getByRole('button', { name: 'Approve this proposal' })).toBeEnabled(),
  );
  await user.click(screen.getByRole('button', { name: 'Approve this proposal' }));
  expect(screen.getByRole('dialog')).toHaveTextContent('Server payload hash');
  await user.click(screen.getByRole('button', { name: 'Confirm decision' }));
  expect(await screen.findByLabelText('Approval: approved')).toBeInTheDocument();
});
it('uses after pagination on plain arrays and discovers exhaustion without a fake total', async () => {
  const cursors: (string | null)[] = [];
  server.use(
    http.get(base, ({ request }) => {
      const after = new URL(request.url).searchParams.get('after');
      cursors.push(after);
      return HttpResponse.json(after ? [] : [baseOf()]);
    }),
  );
  mount('/proposals');
  await screen.findByRole('link', { name: /Review proposal/ });
  await userEvent.setup().click(screen.getByRole('button', { name: 'Next page' }));
  expect(await screen.findByText('No proposals on this page')).toBeInTheDocument();
  expect(cursors).toEqual([null, draftId]);
  expect(screen.getByRole('button', { name: 'Next page' })).toBeDisabled();
});
it('renders AI text as escaped text and requires confirmation before a new proposal', async () => {
  const harness = workflow();
  server.use(
    http.post(`${base}/generate`, () =>
      HttpResponse.json(
        {
          ...generated,
          ai_proposal: { ...generated.ai_proposal, headline: '<img src=x onerror=alert(1)>' },
        },
        { status: 201 },
      ),
    ),
  );
  mount('/campaigns/new', true);
  const user = await direction();
  await user.click(screen.getByRole('button', { name: 'Generate proposal' }));
  expect(
    await screen.findByRole('heading', { name: '<img src=x onerror=alert(1)>' }),
  ).toBeInTheDocument();
  expect(document.querySelector('img[onerror]')).toBeNull();
  await user.click(screen.getByRole('button', { name: 'Change inputs / New proposal' }));
  const dialog = screen.getByRole('dialog');
  expect(dialog).toHaveTextContent('previous saved draft and approval remain unchanged');
  await user.click(within(dialog).getByRole('button', { name: 'Start new proposal' }));
  expect(await screen.findByLabelText('Advertising account')).toHaveValue('');
  expect(harness.calls.some((call) => /delete|edit/i.test(call.path))).toBe(false);
});
