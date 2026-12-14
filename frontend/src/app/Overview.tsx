import { ArrowRight, ArrowUpRight, CheckCircle2, Link2, Megaphone, Sparkles } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useIdentity, useRuntime } from './context';
import { PageHeader, EmptyState, ErrorState, PageSkeleton } from '../shared/ui/components';
import { StudioArtwork, BrandMark } from '../shared/ui/brand';
import { SessionState } from '../features/auth/Gate';
import { useConnections } from '../features/meta/queries';
import { useCampaigns } from '../features/campaigns/queries';
import { CampaignTable } from '../features/campaigns/CampaignTable';
export function Overview() {
  const { identity } = useRuntime();
  const snapshot = useIdentity();
  const connections = useConnections();
  const campaigns = useCampaigns();
  const signedIn = snapshot.phase === 'authenticated';
  const mayRead = identity.has('ads.read');
  const mayManage = identity.has('ads.manage');
  const destination = !signedIn ? '/settings' : mayManage ? '/campaigns/new' : '/campaigns';
  return (
    <>
      <PageHeader
        eyebrow="A little direction. A clearer next step."
        title="Your next move."
        description="Make space for good ideas. Let the evidence guide the rest."
      />
      <section className="studio-hero" aria-labelledby="studio-title">
        <div className="studio-copy">
          <span className="eyebrow">The campaign studio</span>
          <h2 id="studio-title">
            Good ideas.
            <br />
            <em>Clear decisions.</em>
          </h2>
          <p>
            Shape a campaign with context.
            <br className="desktop-only" /> Review the evidence before you act.
          </p>
          <div className="studio-actions">
            <Link to={destination} className="button button-saffron">
              {!signedIn
                ? 'Set up your workspace'
                : mayManage
                  ? 'Prepare a campaign'
                  : 'View campaigns'}{' '}
              <ArrowRight size={17} />
            </Link>
            <span>
              {signedIn
                ? 'Human decisions stay in your hands.'
                : 'Your existing platform identity belongs here.'}
            </span>
          </div>
        </div>
        <StudioArtwork />
        <div className="studio-index" aria-hidden="true">
          01 / Ideas to evidence
        </div>
      </section>
      {!signedIn ? (
        <div className="section-gap">
          <SessionState />
        </div>
      ) : !mayRead ? (
        <section className="surface section-gap">
          <EmptyState title="Your role has no advertising read access">
            Your workspace settings remain available. Ask your platform administrator about the
            access appropriate to your responsibilities.
          </EmptyState>
        </section>
      ) : (
        <>
          <section className="reporting-section">
            <div className="section-heading">
              <h2>Campaign reporting</h2>
              <span className="muted">Choose a campaign to see its own metrics</span>
            </div>
            <div className="metric-grid">
              {[
                {
                  title: 'Delivered-order ROAS',
                  note: 'Delivered outcomes, when observed.',
                  icon: CheckCircle2,
                },
                {
                  title: 'Estimated contribution',
                  note: 'Available with recognized commerce data.',
                  icon: Sparkles,
                },
                {
                  title: 'Meta-reported ROAS',
                  note: 'Informational · not delivered orders.',
                  icon: Megaphone,
                },
              ].map((item) => (
                <div className="metric-card" key={item.title}>
                  <div className="metric-card-label">
                    {item.title}
                    <item.icon size={17} aria-hidden="true" />
                  </div>
                  <div className="metric-placeholder" aria-label="No campaign selected">
                    —
                  </div>
                  <p>{item.note}</p>
                </div>
              ))}
            </div>
          </section>
          <div className="overview-bottom">
            <section className="surface campaign-overview">
              <div className="section-heading">
                <h2>Campaigns in view</h2>
                {campaigns.data && (
                  <span className="muted">{campaigns.data.items.length} shown on this page</span>
                )}
                <Link className="text-link" to="/campaigns">
                  View campaigns <ArrowUpRight size={15} />
                </Link>
              </div>
              {campaigns.isPending ? (
                <PageSkeleton label="Loading your campaigns" />
              ) : campaigns.isError ? (
                <ErrorState
                  error={campaigns.error}
                  retry={() => {
                    void campaigns.refetch();
                  }}
                />
              ) : (
                <CampaignTable items={campaigns.data?.items ?? []} />
              )}
            </section>
            <aside className="next-step-panel" aria-label="Suggested next step">
              <BrandMark />
              <span className="eyebrow">A useful next step</span>
              <h2>
                Stay connected.
                <br />
                Start with context.
              </h2>
              {connections.isPending ? (
                <p>Checking your connection information…</p>
              ) : connections.isError ? (
                <p>
                  Connection information is unavailable. Open connections to review the response.
                </p>
              ) : (
                <p>
                  {connections.data?.some((item) => item.status === 'CONNECTED')
                    ? 'Your connection list contains a connected connection. Review available ad accounts and their currency before planning a campaign.'
                    : 'Review account readiness before starting your next proposal.'}
                </p>
              )}
              <Link className="text-link" to="/connections">
                Open connections <ArrowRight size={16} />
              </Link>
              <Link2 className="next-step-watermark" aria-hidden="true" />
            </aside>
          </div>
        </>
      )}
      <div className="workflow-note">
        <span>Ideas</span>
        <i aria-hidden="true" />
        <span>Evidence</span>
        <i aria-hidden="true" />
        <span>Human decisions</span>
      </div>
    </>
  );
}
