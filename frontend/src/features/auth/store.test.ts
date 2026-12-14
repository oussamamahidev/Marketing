import { onlineManager } from '@tanstack/react-query';
import { ApiError } from '../../shared/api/errors';
import { IdentityStore } from './store';
import { capabilities } from './host';
import { createRuntime } from '../../app/runtime';
import { sellerB, session, testHost } from '../../test/fixtures';
it('maps seller admin permissions without granting platform admin', () => {
  const value = session({ roles: ['ads_admin'] });
  expect(capabilities(value).has('ads.admin')).toBe(true);
  expect(value.isPlatformAdmin).toBe(false);
});
it('keeps viewer and approver capabilities distinct', () => {
  expect([...capabilities(session({ roles: ['ads_viewer'] }))]).toEqual(['ads.read']);
  expect(capabilities(session({ roles: ['ads_approver'] })).has('ads.manage')).toBe(false);
});
it('clears cached seller data and mutations synchronously when identity changes', async () => {
  const host = testHost();
  const runtime = createRuntime(host, 'http://api.local');
  const stop = runtime.identity.start();
  await vi.waitFor(() => expect(runtime.identity.getSnapshot().phase).toBe('authenticated'));
  runtime.query.setQueryData(['private'], { seller: 'A' });
  runtime.query.getMutationCache().build(runtime.query, { mutationFn: async () => undefined });
  host.setSession(session({ sellerId: sellerB }));
  expect(runtime.query.getQueryCache().getAll()).toHaveLength(0);
  expect(runtime.query.getMutationCache().getAll()).toHaveLength(0);
  await vi.waitFor(() => expect(runtime.identity.getSnapshot().session?.sellerId).toBe(sellerB));
  stop();
});
it('ignores a host session lookup superseded by a later lookup', async () => {
  const host = testHost();
  let release!: (s: ReturnType<typeof session>) => void;
  host.getSession = vi
    .fn()
    .mockImplementationOnce(
      () =>
        new Promise((r) => {
          release = r;
        }),
    )
    .mockResolvedValue(session({ sellerId: sellerB }));
  const identity = new IdentityStore(host);
  const old = identity.reload();
  await identity.reload();
  release(session());
  await old;
  expect(identity.getSnapshot().session?.sellerId).toBe(sellerB);
});
it('fails closed on invalid host identity instead of decoding or minting tokens', async () => {
  const host = testHost();
  host.getSession = vi.fn().mockResolvedValue({ sellerId: 'invalid' });
  const identity = new IdentityStore(host);
  await identity.reload();
  expect(identity.getSnapshot().phase).toBe('unavailable');
});

it('does not clear the new seller when an older host refresh fails', async () => {
  const host = testHost();
  const identity = new IdentityStore(host);
  const stop = identity.start();
  await vi.waitFor(() => expect(identity.getSnapshot().phase).toBe('authenticated'));
  let reject!: (reason: Error) => void;
  const pending = identity.runHostAction(
    () =>
      new Promise<void>((_resolve, rejectAction) => {
        reject = rejectAction;
      }),
  );
  host.setSession(session({ sellerId: sellerB }));
  await vi.waitFor(() => expect(identity.getSnapshot().session?.sellerId).toBe(sellerB));
  reject(new Error('Old refresh failed'));
  await pending;
  expect(identity.getSnapshot().phase).toBe('authenticated');
  expect(identity.getSnapshot().session?.sellerId).toBe(sellerB);
  stop();
});

it('does not pause an offline mutation and replay it after reconnection', async () => {
  const runtime = createRuntime(testHost(), 'http://api.local');
  const action = vi.fn(async () => {
    throw new ApiError('NETWORK_ERROR');
  });
  const mutation = runtime.query.getMutationCache().build(runtime.query, { mutationFn: action });
  onlineManager.setOnline(false);
  try {
    await expect(mutation.execute(undefined)).rejects.toMatchObject({ code: 'NETWORK_ERROR' });
    expect(action).toHaveBeenCalledTimes(1);
    expect(mutation.state.isPaused).toBe(false);
    onlineManager.setOnline(true);
    await runtime.query.resumePausedMutations();
    expect(action).toHaveBeenCalledTimes(1);
  } finally {
    onlineManager.setOnline(true);
    runtime.dispose();
  }
});
