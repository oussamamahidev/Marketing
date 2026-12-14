// This entry replaces main.tsx only in the isolated demonstration container.
import './shared/api/validation-policy';
import './app/styles.css';
import { createRoot } from 'react-dom/client';
import { App } from './app/App';
import { createRuntime } from './app/runtime';
import { sessionSchema, type HostIdentityAdapter } from './features/auth/host';

async function start() {
  if (location.origin !== 'http://127.0.0.1:5174') throw Error();
  const response = await fetch('/demo/session', {
    method: 'POST',
    credentials: 'omit',
    headers: { 'X-Atlas-Demo': '1' },
  });
  if (!response.ok) throw Error();
  const data = await response.json();
  const session = sessionSchema.parse(data.session);
  const host: HostIdentityAdapter = {
    version: 1,
    getSession: async () => session,
    getAccessToken: async () => data.token,
    subscribe: () => () => {},
    catalog: {
      approvedMediaOrigins: [],
      listProducts: async () => data.products,
      listCreatives: async ({ productId }) =>
        data.creatives.filter((item: { productId: string }) => item.productId === productId),
    },
    metaOAuth: {
      scopes: ['ads_read', 'ads_management'],
      launchAuthorization: async ({ state, connectionId, signal }) => {
        const result = await fetch('/demo/complete', {
          method: 'POST',
          credentials: 'omit',
          signal,
          headers: { Authorization: 'Bearer ' + data.token, 'Content-Type': 'application/json' },
          body: JSON.stringify({ state, connection_id: connectionId }),
        });
        if (!result.ok) throw Error();
      },
    },
  };
  const runtime = createRuntime(
    host,
    location.origin,
    { generation: true, publication: true },
    { operations: true, analysis: true },
  );
  document.title = 'SIMULATED · Atlas Studio';
  const style = document.createElement('style');
  style.textContent =
    'body{padding-top:34px}.desktop-rail{top:34px}.demo-banner{position:fixed;inset:0 0 auto;z-index:90;text-align:center;background:#ffda88;color:#233b31;font:700 13px/34px system-ui}';
  document.head.append(style);
  createRoot(document.getElementById('root')!).render(
    <>
      <div className="demo-banner">DEMO · Simulated Meta, shop &amp; AI · No spend</div>
      <App runtime={runtime} />
    </>,
  );
}
start().catch(() => {
  document.getElementById('root')!.textContent =
    'Demo unavailable. Open http://127.0.0.1:5174/ after the demo starts.';
});
