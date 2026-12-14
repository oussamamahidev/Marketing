import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';
import { account, connection } from './fixtures';
export const server = setupServer(
  http.get('http://api.local/api/v1/notifications', () =>
    HttpResponse.json({ items: [], next_cursor: null }),
  ),
  http.get('http://api.local/meta/connections', () => HttpResponse.json([connection])),
  http.get('http://api.local/meta/connections/ad-accounts', () => HttpResponse.json([account])),
  http.get('http://api.local/api/v1/campaigns', () =>
    HttpResponse.json({ items: [], next_cursor: null }),
  ),
);
