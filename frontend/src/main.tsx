import './shared/api/validation-policy';
import React, { Component, type ReactNode } from 'react';
import ReactDOM from 'react-dom/client';
import './app/styles.css';
import { App } from './app/App';
import { createRuntime } from './app/runtime';
class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <main className="fatal-screen">
        <span className="eyebrow">Maroc Affiliate</span>
        <h1>Let’s reset the workspace.</h1>
        <p>An unexpected interface error occurred. No action is retried automatically.</p>
        <button className="button button-primary" onClick={() => window.location.reload()}>
          Reload workspace
        </button>
      </main>
    ) : (
      this.props.children
    );
  }
}
const root = ReactDOM.createRoot(document.getElementById('root')!);
try {
  const runtime = createRuntime();
  root.render(
    <React.StrictMode>
      <ErrorBoundary>
        <App runtime={runtime} />
      </ErrorBoundary>
    </React.StrictMode>,
  );
} catch {
  root.render(
    <main className="fatal-screen">
      <span className="eyebrow">Maroc Affiliate / Setup</span>
      <h1>The workspace needs a valid API origin.</h1>
      <p>
        Ask your platform administrator to configure a credential-free API origin. No credentials
        belong in public frontend configuration.
      </p>
    </main>,
  );
}
