import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowRight, Image, ShieldCheck } from 'lucide-react';
import { useRuntime } from '../../app/context';
import { useCampaign } from '../campaigns/queries';
import { approvedMediaUrl } from '../catalog/contracts';
import { MediaPreview } from '../catalog/Selectors';
import { materialMatches, type Approval, type GeneratedProposal, type Proposal } from './contracts';
import { useProposal, useWorkspace } from './hooks';
import {
  ConfirmDialog,
  ErrorState,
  MoneyValue,
  Notice,
  PageHeader,
  PageSkeleton,
  StatusBadge,
} from '../../shared/ui/components';
import { uuid } from '../../shared/api/schemas';
function instant(value: string) {
  return (
    new Intl.DateTimeFormat('en-GB', {
      dateStyle: 'medium',
      timeStyle: 'short',
      timeZone: 'UTC',
    }).format(new Date(value)) + ' UTC'
  );
}
function Facts({ draft }: { draft: Proposal }) {
  return (
    <dl className="fact-list material-facts">
      <div>
        <dt>Advertising account</dt>
        <dd>{draft.ad_account_id}</dd>
      </div>
      <div>
        <dt>Product reference</dt>
        <dd>{draft.product_id}</dd>
      </div>
      <div>
        <dt>Creative reference</dt>
        <dd>{draft.creative_id}</dd>
      </div>
      <div>
        <dt>Server daily budget</dt>
        <dd>
          <MoneyValue centimes={draft.budget_centimes} />
        </dd>
      </div>
      <div>
        <dt>Objective</dt>
        <dd>{draft.goal}</dd>
      </div>
      <div>
        <dt>Draft version</dt>
        <dd>{draft.version}</dd>
      </div>
      <div>
        <dt>Instructions</dt>
        <dd className="preserve-lines">{draft.instructions || 'No additional instructions'}</dd>
      </div>
    </dl>
  );
}
function ApprovalFacts({ approval }: { approval: Approval }) {
  return (
    <dl className="fact-list material-facts">
      <div>
        <dt>Approval reference</dt>
        <dd>{approval.approval_id}</dd>
      </div>
      <div>
        <dt>Approval snapshot version</dt>
        <dd>{approval.proposal_version}</dd>
      </div>
      <div>
        <dt>Server payload hash</dt>
        <dd className="payload-hash">{approval.payload_hash}</dd>
      </div>
      <div>
        <dt>Expires</dt>
        <dd>
          {instant(approval.expires_at)}
          <small className="table-subtext">Server expiry validation is authoritative.</small>
        </dd>
      </div>
      <div>
        <dt>Requested by</dt>
        <dd>{approval.requested_by}</dd>
      </div>
      <div>
        <dt>Requested at</dt>
        <dd>{instant(approval.requested_at)}</dd>
      </div>
      <div>
        <dt>Decision</dt>
        <dd>
          <StatusBadge value={approval.status} namespace="Approval" />
        </dd>
      </div>
      {approval.decided_at && (
        <div>
          <dt>Decision time / actor</dt>
          <dd>
            {instant(approval.decided_at)} · {approval.decided_by}
          </dd>
        </div>
      )}
    </dl>
  );
}
function FullReview({ full }: { full: GeneratedProposal }) {
  const { proposals, identity } = useRuntime();
  const review = proposals.getSnapshot().reviews.get(full.draft_id);
  const media = approvedMediaUrl(
    review?.creative?.mediaUrl ?? null,
    identity.host?.catalog?.approvedMediaOrigins ?? [],
  );
  const ai = full.ai_proposal;
  return (
    <div className="proposal-review-grid">
      <article className="ad-concept">
        <p className="eyebrow">Ad concept / Not a Meta placement preview</p>
        {media ? (
          <MediaPreview
            src={media}
            alt={`Authorized creative: ${review?.creative?.title ?? 'Selected creative'}`}
            fallback={
              <div className="ad-placeholder">
                <Image aria-hidden="true" />
                <span>Preview unavailable</span>
              </div>
            }
          />
        ) : (
          <div className="ad-placeholder">
            <Image aria-hidden="true" />
            <span>Authorized media is unavailable</span>
          </div>
        )}
        <div className="ad-copy">
          <h2>{ai.headline}</h2>
          <p className="preserve-lines">{ai.primary_text}</p>
          <span className="concept-cta">{ai.call_to_action.replaceAll('_', ' ')}</span>
        </div>
      </article>
      <section className="surface advice-paper">
        <p className="eyebrow">AI advice</p>
        <h2>The reasoning, made visible.</h2>
        <p className="preserve-lines">{ai.explanation}</p>
        <h3>Evidence supplied by the AI</h3>
        <ul>
          {ai.evidence.map((item, index) => (
            <li key={index}>{item}</li>
          ))}
        </ul>
        <p className="fine-print">
          Advice is not audited financial truth. Final eligibility and delivered profitability come
          from authoritative server data.
        </p>
        <dl className="fact-list">
          <div>
            <dt>Target locations</dt>
            <dd>{ai.targeting.locations.join(', ')}</dd>
          </div>
          <div>
            <dt>Currency / objective</dt>
            <dd>
              {ai.currency} · {ai.objective}
            </dd>
          </div>
          <div>
            <dt>Prompt version</dt>
            <dd>{full.ai_prompt_version}</dd>
          </div>
          <div>
            <dt>Model version</dt>
            <dd>{full.ai_model_version}</dd>
          </div>
          <div>
            <dt>AI usage</dt>
            <dd>
              {full.ai_input_tokens} input / {full.ai_output_tokens} output tokens
            </dd>
          </div>
          <div>
            <dt>Reported AI cost estimate</dt>
            <dd>
              <MoneyValue centimes={full.ai_estimated_cost_centimes} />
            </dd>
          </div>
        </dl>
      </section>
    </div>
  );
}
export function ProposalReview({
  screen = 'review',
}: {
  screen?: 'review' | 'approval' | 'publication';
}) {
  const { draftId } = useParams();
  const { proposals, identity } = useRuntime();
  const state = useWorkspace();
  const query = useProposal(draftId);
  const campaign = useCampaign(screen === 'publication' ? draftId : undefined);
  const navigate = useNavigate();
  const [dialog, setDialog] = useState<'request' | 'APPROVE' | 'REJECT' | 'publish'>();
  const [localError, setLocalError] = useState<unknown>();
  const [changing, setChanging] = useState(false);
  const review = draftId ? state.reviews.get(draftId) : undefined;
  const base = query.data;
  const full = review?.full;
  const matching = !!base && !!full && materialMatches(base, full);
  const approval = review?.approval;
  const pendingMatches =
    matching &&
    approval?.status === 'PENDING' &&
    base?.status === 'PENDING_APPROVAL' &&
    base.version === approval.proposal_version + 1 &&
    full?.version === approval.proposal_version;
  const approvedMatches =
    matching &&
    approval?.status === 'APPROVED' &&
    base?.status === 'APPROVED' &&
    base.version === approval.proposal_version + 2;
  const operation =
    screen === 'publication'
      ? review?.publication
      : screen === 'approval'
        ? review?.decisionOperation
        : review?.approvalOperation;
  async function refresh() {
    setLocalError(undefined);
    await query.refetch();
    if (screen === 'publication') {
      await campaign.refetch();
    }
  }
  async function confirm() {
    if (!draftId || !dialog) return;
    setLocalError(undefined);
    try {
      if (dialog === 'request') {
        await proposals.requestApproval(draftId);
        void navigate(`/proposals/${draftId}/approval`);
      } else if (dialog === 'publish') await proposals.publish(draftId);
      else await proposals.decide(draftId, dialog);
      setDialog(undefined);
      await query.refetch();
      if (screen === 'publication') await campaign.refetch();
    } catch (error) {
      setLocalError(error);
      setDialog(undefined);
      await query.refetch();
      if (screen === 'publication') await proposals.observe(draftId).catch(() => {});
    }
  }
  if (!uuid.safeParse(draftId).success)
    return (
      <Notice title="Proposal reference is invalid">Open a saved proposal from the library.</Notice>
    );
  if (query.isPending) return <PageSkeleton label="Loading saved proposal fields" />;
  if (query.isError)
    return (
      <ErrorState
        error={query.error}
        retry={() => {
          void refresh();
        }}
      />
    );
  if (!base) return null;
  return (
    <>
      <PageHeader
        eyebrow={`Proposal / ${screen}`}
        title={
          screen === 'review'
            ? 'Read every detail.'
            : screen === 'approval'
              ? 'A deliberate decision.'
              : 'Before anything is published.'
        }
        description={
          screen === 'review'
            ? 'Server fields and AI advice have distinct roles in this review.'
            : 'Account, amount and the exact approval context stay at the center.'
        }
        action={
          <Link to="/proposals" className="text-link">
            Proposal library <ArrowRight size={15} />
          </Link>
        }
      />
      <nav className="review-tabs" aria-label="Proposal journey">
        <Link to={`/proposals/${draftId}`} aria-current={screen === 'review' ? 'page' : undefined}>
          01 Review
        </Link>
        <Link
          to={`/proposals/${draftId}/approval`}
          aria-current={screen === 'approval' ? 'page' : undefined}
        >
          02 Approval
        </Link>
        <Link
          to={`/proposals/${draftId}/publication`}
          aria-current={screen === 'publication' ? 'page' : undefined}
        >
          03 Publication
        </Link>
      </nav>
      <section className="surface review-authority">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Server-sourced material fields</p>
            <h2>
              <MoneyValue centimes={base.budget_centimes} /> <small>per day</small>
            </h2>
          </div>
          <StatusBadge value={base.status} namespace="Proposal" />
        </div>
        <Facts draft={base} />
      </section>
      {!full ? (
        <Notice title="Full proposal review unavailable" kind="warning">
          This GET response contains base fields only. Full AI content and approval snapshots cannot
          be recovered after refresh or in another session. Exact-review decisions and publication
          remain unavailable. A manual draft also has no AI approval payload.
        </Notice>
      ) : !matching ? (
        <Notice title="The available proposal changed" kind="warning">
          The current base fields differ from the full response received in this session. Dependent
          decisions are blocked. Refresh available status or start a distinct proposal.
        </Notice>
      ) : (
        <>
          <div className="section-gap">
            <Notice title="Same-session review">
              Full AI content comes from the generation response held in this identity’s memory. It
              is not an independently retrievable approval snapshot. Changing identity or refreshing
              loses this review.
            </Notice>
          </div>
          <FullReview full={full} />
        </>
      )}
      {(localError || operation?.error) && <ErrorState error={localError ?? operation?.error} />}
      {operation?.phase === 'unknown' && (
        <Notice title="The action outcome is unknown" kind="warning">
          The server may have completed this action. It will not be retried automatically. Available
          reads do not provide full execution or approval history.
          <p className="support-id">Operation reference: {operation.reference}</p>
        </Notice>
      )}
      {operation?.phase === 'sending' && <p role="status">Waiting for the server’s decision.</p>}
      {screen === 'review' && (
        <section className="surface review-controls">
          <h2>Ready for a human decision?</h2>
          <p className="muted">Requesting approval is separate from deciding it.</p>
          <div className="studio-actions">
            <button
              className="button button-primary"
              disabled={
                !identity.has('ads.manage') ||
                !matching ||
                !!review?.approvalOperation ||
                !['DRAFT', 'PENDING_APPROVAL'].includes(base.status)
              }
              onClick={() => setDialog('request')}
            >
              Request approval
            </button>
            {approval && (
              <Link className="button button-secondary" to={`/proposals/${draftId}/approval`}>
                View approval metadata
              </Link>
            )}
            {identity.has('ads.manage') && (
              <button className="text-button" onClick={() => setChanging(true)}>
                Change inputs / New proposal
              </button>
            )}
          </div>
        </section>
      )}
      {screen === 'approval' && (
        <section className="surface decision-paper">
          <p className="eyebrow">Human approval / Same session</p>
          <h2>Review the request.</h2>
          {approval ? (
            <ApprovalFacts approval={approval} />
          ) : (
            <Notice title="No approval metadata in this session">
              Request metadata must come from the actual server response. An approval ID in a URL
              does not establish review or authority.
            </Notice>
          )}
          {!identity.has('ads.approve') && (
            <div className="section-gap">
              <Notice title="Approval permission is required">
                Requesting this approval does not grant permission to decide it.
              </Notice>
            </div>
          )}
          <div className="studio-actions">
            <button
              className="button button-primary"
              disabled={
                !identity.has('ads.approve') || !pendingMatches || !!review?.decisionOperation
              }
              onClick={() => setDialog('APPROVE')}
            >
              Approve this proposal
            </button>
            <button
              className="button button-secondary"
              disabled={
                !identity.has('ads.approve') || !pendingMatches || !!review?.decisionOperation
              }
              onClick={() => setDialog('REJECT')}
            >
              Reject this proposal
            </button>
            {approval?.status === 'APPROVED' && (
              <Link className="text-link" to={`/proposals/${draftId}/publication`}>
                Review publication <ArrowRight size={15} />
              </Link>
            )}
          </div>
        </section>
      )}
      {screen === 'publication' && (
        <section className="surface decision-paper">
          <p className="eyebrow">Publication / Explicit human intent</p>
          <h2>Publication starts paused.</h2>
          {approval && <ApprovalFacts approval={approval} />}
          {!proposals.readiness.publication && (
            <Notice title="Live publication is unavailable" kind="warning">
              Complete review access and verified backend publication safety are required. This
              screen cannot spend or activate a campaign.
            </Notice>
          )}
          {review?.publication?.result && (
            <dl className="fact-list">
              <div>
                <dt>Execution status</dt>
                <dd>
                  <StatusBadge value={review.publication.result.status} namespace="Execution" />
                </dd>
              </div>
              <div>
                <dt>External delivery status</dt>
                <dd>{review.publication.result.external_status ?? 'Not reported'}</dd>
              </div>
              <div>
                <dt>Publication result</dt>
                <dd>
                  {review.publication.result.status === 'PUBLISHED'
                    ? 'Publication confirmed. Activation is a separate action.'
                    : 'Publication is not confirmed.'}
                </dd>
              </div>
            </dl>
          )}
          {campaign.data && (
            <p className="muted">
              Latest available campaign state: {campaign.data.status}; external:{' '}
              {campaign.data.external_status ?? 'not reported'}. This is a campaign read, not
              execution history.
            </p>
          )}
          {review?.publication?.phase === 'pending' && (
            <Notice title="Publication is still pending" kind="warning">
              A pending response is not confirmation. Use available status reads; backend
              reconciliation remains authoritative.
            </Notice>
          )}
          <div className="studio-actions">
            <button
              className="button button-primary"
              disabled={
                !proposals.readiness.publication ||
                !identity.has('ads.manage') ||
                !approvedMatches ||
                !!review?.publication
              }
              onClick={() => setDialog('publish')}
            >
              Confirm publication
            </button>
            <button
              className="button button-secondary"
              onClick={() => {
                void refresh();
              }}
            >
              Refresh available status
            </button>
          </div>
        </section>
      )}
      <p className="workflow-note">
        <ShieldCheck size={15} />
        No automatic approval, publication or activation.
      </p>
      <ConfirmDialog
        open={!!dialog}
        onOpenChange={(open) => {
          if (!open) setDialog(undefined);
        }}
        title={
          dialog === 'request'
            ? 'Request a review of this proposal?'
            : dialog === 'publish'
              ? 'Publish this exact proposal?'
              : dialog === 'APPROVE'
                ? 'Approve this exact proposal?'
                : 'Reject this proposal?'
        }
        description="Review the server account, daily budget, instructions and approval metadata. This is an explicit human action."
        footer={
          <>
            <button className="button button-secondary" onClick={() => setDialog(undefined)}>
              Keep reviewing
            </button>
            <button
              className="button button-primary"
              disabled={operation?.phase === 'sending'}
              onClick={() => {
                void confirm();
              }}
            >
              {dialog === 'request'
                ? 'Confirm approval request'
                : dialog === 'publish'
                  ? 'Publish paused campaign'
                  : 'Confirm decision'}
            </button>
          </>
        }
      >
        <Facts draft={base} />
        {approval && <ApprovalFacts approval={approval} />}
      </ConfirmDialog>
      <ConfirmDialog
        open={changing}
        onOpenChange={setChanging}
        title="Start a distinct proposal?"
        description="Changing inputs starts a new proposal. The previous saved draft and approval remain unchanged on the server."
        footer={
          <>
            <button className="button button-secondary" onClick={() => setChanging(false)}>
              Keep this proposal
            </button>
            <button
              className="button button-primary"
              onClick={() => {
                proposals.newProposal();
                setChanging(false);
                void navigate('/campaigns/new');
              }}
            >
              Start new proposal
            </button>
          </>
        }
      />
    </>
  );
}
