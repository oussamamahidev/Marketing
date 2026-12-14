import { ArrowRight, KeyRound, Link2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import type { ReactNode } from 'react';
import type { Permission } from './host';
import type { RouteAccess } from './route-access';
import { useIdentity, useRuntime } from '../../app/context';
import { EmptyState, PageHeader, PageSkeleton, PermissionDenied } from '../../shared/ui/components';
export function IdentityGate({
  permission = 'ads.read',
  context,
  children,
}: {
  permission?: Permission;
  context: RouteAccess;
  children: ReactNode;
}) {
  const snapshot = useIdentity();
  const { identity } = useRuntime();
  if (snapshot.phase === 'checking') return <PageSkeleton label="Checking your platform session" />;
  if (snapshot.phase !== 'authenticated')
    return (
      <>
        <PageHeader
          eyebrow="Your seller workspace"
          title={context.title}
          description={context.description}
        />
        <SessionState />
        <section
          className="surface settings-surface section-gap"
          aria-label={`${context.title} access requirements`}
        >
          <h2>{context.requirementsTitle}</h2>
          <ul>
            {context.requirements.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
          <Link className="text-link" to={context.relatedPath}>
            {context.relatedLabel} <ArrowRight size={15} />
          </Link>
        </section>
      </>
    );
  if (!identity.has(permission)) return <PermissionDenied />;
  return <>{children}</>;
}
export function SessionState() {
  const snapshot = useIdentity();
  const { identity } = useRuntime();
  const missing = snapshot.phase === 'setup';
  return (
    <section className="surface session-state">
      <EmptyState
        icon={missing ? <Link2 /> : <KeyRound />}
        title={
          missing
            ? 'Bring your platform session with you.'
            : snapshot.phase === 'unavailable'
              ? 'Your platform session is unavailable'
              : snapshot.expired
                ? 'Your session has expired'
                : 'Sign in through Maroc Affiliate'
        }
        action={
          <div className="inline-actions">
            {identity.host?.signIn && (
              <button
                className="button button-primary"
                onClick={() => {
                  void identity.runHostAction(async () => {
                    await identity.host?.signIn?.();
                  });
                }}
              >
                Continue to sign in <ArrowRight size={16} />
              </button>
            )}
            {snapshot.phase === 'unavailable' && (
              <button
                className="button button-secondary"
                onClick={() => {
                  void identity.reload();
                }}
              >
                Check session again
              </button>
            )}
            <Link className="text-link" to="/settings">
              View workspace setup <ArrowRight size={15} />
            </Link>
          </div>
        }
      >
        {missing
          ? 'Connect this workspace to your existing Maroc Affiliate sign-in. Your platform administrator can complete the integration; no separate password or advertising credentials are needed here.'
          : 'Use your existing platform identity to access seller-scoped accounts and campaigns. Nothing from another seller is shown in this workspace.'}
      </EmptyState>
    </section>
  );
}
