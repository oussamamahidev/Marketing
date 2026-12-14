import { z } from 'zod';
// Avoid Zod's caught Function() capability probe under the document's strict CSP.
// Validation remains enabled; no unsafe-eval exception is granted to the browser.
z.config({ jitless: true });

export { z };
