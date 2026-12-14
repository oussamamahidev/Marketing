import '../../src/shared/api/validation-policy';
// Test-only entry: never imported by src/main.tsx or built into production dist.
import { createRoot } from 'react-dom/client';
import { App } from '../../src/app/App';
import { createRuntime } from '../../src/app/runtime';
import { resolveHost } from '../../src/features/auth/host';
import '../../src/app/styles.css';
const runtime = createRuntime(
  resolveHost(),
  window.location.origin,
  {
    generation: true,
    publication: true,
  },
  { operations: true, analysis: true },
);
createRoot(document.getElementById('root')!).render(<App runtime={runtime} />);
