import { useEffect, useState, useSyncExternalStore } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { Activity, ArrowRight, Feather, MessageSquare, Plus, Square, Sparkles } from 'lucide-react';
import { useIdentity, useRuntime, useScope } from '../../app/context';
import { ApiError } from '../../shared/api/errors';
import { uuid } from '../../shared/api/schemas';
import { parseBudget, shortId } from '../../shared/ui/format';
import { BrandMark } from '../../shared/ui/brand';
import {
  ConfirmDialog,
  EmptyState,
  ErrorState,
  Field,
  Notice,
  PageHeader,
  PageSkeleton,
  StatusBadge,
} from '../../shared/ui/components';
import { ReportingPeriod, useReportingPeriod } from '../../shared/ui/ReportingPeriod';
import { usePageVisible } from '../../shared/ui/visibility';
import { useCampaign, useCampaigns } from '../campaigns/queries';
import { CursorControls, useCursor } from '../../shared/ui/CursorControls';
import { StoredOperation } from './StoredOperation';
import { CatalogSelectors } from '../catalog/Selectors';
import type { CreativeSummary, ProductSummary } from '../catalog/contracts';
import { useAdAccounts } from '../meta/queries';
import { objective } from '../proposals/contracts';
import { intents, messageBody, type Intent, type MessageBody } from './contracts';
import { assistantTransport } from './policy';
import { AssistantResult } from './Results';
const choices = {
  explain_campaign: {
    title: 'Explain campaign',
    description: 'Explain the saved campaign status.',
    icon: MessageSquare,
  },
  inspect_metrics: {
    title: 'Inspect metrics',
    description: 'Read persisted advertising and delivered-order evidence.',
    icon: Activity,
  },
  list_recommendations: {
    title: 'View recommendations',
    description: 'Summarize saved advisory runs.',
    icon: Sparkles,
  },
  start_proposal: {
    title: 'Draft a proposal',
    description: 'Generate an unpublished strategy from authorized inputs.',
    icon: Feather,
  },
};
interface Selection {
  product?: ProductSummary;
  creative?: CreativeSummary;
  account: string;
  objective: 'SALES' | 'TRAFFIC' | 'LEADS';
  budget: string;
  locations: string;
}
function ProposalContext({
  selection,
  change,
}: {
  selection: Selection;
  change(patch: Partial<Selection>): void;
}) {
  const accounts = useAdAccounts();
  return (
    <div className="assistant-proposal-context">
      {accounts.isPending ? (
        <PageSkeleton label="Loading authorized ad accounts" />
      ) : accounts.isError ? (
        <ErrorState
          error={accounts.error}
          retry={() => {
            void accounts.refetch();
          }}
        />
      ) : (
        <Field label="Proposal advertising account" id="assistant-account">
          <select
            id="assistant-account"
            value={selection.account}
            onChange={(e) => change({ account: e.target.value })}
          >
            <option value="">Choose an authorized account</option>
            {accounts.data.map((item) => (
              <option
                key={item.external_account_id}
                value={item.external_account_id}
                disabled={!item.is_active || item.currency !== 'MAD'}
              >
                {item.name} · {item.currency}
              </option>
            ))}
          </select>
        </Field>
      )}
      <CatalogSelectors
        selectedProductId={selection.product?.productId ?? null}
        selectedCreativeId={selection.creative?.creativeId}
        onProduct={(product) => change({ product, creative: undefined })}
        onCreative={(creative) => change({ creative })}
      />
      <div className="assistant-form-grid">
        <Field label="Proposal objective" id="assistant-objective">
          <select
            id="assistant-objective"
            value={selection.objective}
            onChange={(e) => change({ objective: objective.parse(e.target.value) })}
          >
            {['SALES', 'TRAFFIC', 'LEADS'].map((value) => (
              <option key={value}>{value}</option>
            ))}
          </select>
        </Field>
        <Field
          label="Proposal daily budget (MAD)"
          id="assistant-budget"
          help="The server applies budget and eligibility policy."
        >
          <input
            id="assistant-budget"
            inputMode="decimal"
            value={selection.budget}
            onChange={(e) => change({ budget: e.target.value })}
          />
        </Field>
      </div>
      <Field label="Proposal target locations" id="assistant-locations">
        <input
          id="assistant-locations"
          value={selection.locations}
          onChange={(e) => change({ locations: e.target.value })}
        />
      </Field>
    </div>
  );
}
export function Assistant() {
  const { threadId } = useParams(),
    [params, setParams] = useSearchParams(),
    navigate = useNavigate();
  const { assistant, identity, query } = useRuntime(),
    scope = useScope(),
    visible = usePageVisible();
  const snapshot = useSyncExternalStore(assistant.subscribe, assistant.getSnapshot),
    currentIdentity = useIdentity();
  const validThread = uuid.safeParse(threadId).success;
  const thread = useQuery({
    queryKey: [...scope, 'assistant-thread', threadId],
    enabled: validThread && currentIdentity.phase === 'authenticated' && identity.has('ads.read'),
    queryFn: ({ signal }) => assistant.loadThread(threadId!, signal),
    retry: false,
  });
  const [intent, setIntent] = useState<Intent>('explain_campaign'),
    [text, setText] = useState('');
  const [selection, setSelection] = useState<Selection>({
    account: '',
    objective: 'SALES',
    budget: '',
    locations: 'MA',
  });
  const [creating, setCreating] = useState(false),
    [error, setError] = useState<unknown>(),
    [replay, setReplay] = useState(false);
  const campaignId = params.get('campaign_id') ?? undefined;
  const campaignPages = useCursor('campaign_cursor');
  const validCampaignPage = !campaignPages.cursor || uuid.safeParse(campaignPages.cursor).success;
  const campaigns = useCampaigns(campaignPages.cursor, {}, intent !== 'start_proposal'),
    campaign = useCampaign(intent === 'start_proposal' ? undefined : campaignId),
    period = useReportingPeriod();
  const attempt = threadId ? snapshot.attempts.get(threadId) : undefined;
  const waiting =
    !!attempt && (attempt.listening || ['working', 'pending', 'unknown'].includes(attempt.phase));
  useEffect(() => {
    if (!threadId || !validThread) return;
    assistant.enter(threadId);
    return () => assistant.leave(threadId);
  }, [assistant, threadId, validThread]);
  useEffect(() => {
    if (
      !threadId ||
      !visible ||
      !attempt?.operationId ||
      attempt.listening ||
      attempt.phase !== 'pending' ||
      attempt.recoveryError ||
      attempt.polls >= assistantTransport.maxAutomaticPolls
    )
      return;
    const timeout = window.setTimeout(() => {
      void assistant.recover(threadId, true).catch(() => {});
    }, assistantTransport.pollIntervalMs);
    return () => window.clearTimeout(timeout);
  }, [assistant, threadId, visible, attempt]);
  useEffect(() => {
    if (
      threadId &&
      attempt &&
      !attempt.listening &&
      (attempt.phase === 'completed' ||
        attempt.phase === 'failed' ||
        attempt.recoveryError?.code === 'RESOURCE_NOT_FOUND')
    )
      void query.invalidateQueries({ queryKey: [...scope, 'assistant-thread', threadId] });
  }, [query, threadId, attempt, scope]);
  const [clock, setClock] = useState(() => Date.now());
  const expiry = thread.data?.thread.expires_at;
  useEffect(() => {
    if (!expiry || Date.parse(expiry) <= clock) return;
    const timer = window.setTimeout(
      () => setClock(Date.now()),
      Math.min(Math.max(0, Date.parse(expiry) - Date.now()), 2 ** 31 - 1),
    );
    return () => window.clearTimeout(timer);
  }, [expiry, clock]);
  const expired = !!expiry && Date.parse(expiry) <= clock;
  async function createThread() {
    if (creating) return;
    setCreating(true);
    setError(undefined);
    const epoch = identity.getSnapshot().epoch;
    try {
      const created = await assistant.create();
      if (identity.isCurrent(epoch))
        await navigate(`/assistant/${created.thread_id}${params.size ? '?' + params : ''}`);
    } catch (failure) {
      if (identity.isCurrent(epoch)) setError(failure);
    } finally {
      if (identity.isCurrent(epoch)) setCreating(false);
    }
  }
  function buildMessage(): MessageBody {
    if (intent === 'start_proposal') {
      if (
        !selection.product ||
        !selection.creative ||
        selection.creative.productId !== selection.product.productId
      )
        throw new ApiError('VALIDATION_FAILED', 422);
      return messageBody.parse({
        intent,
        text,
        proposal: {
          product_id: selection.product.productId,
          creative_id: selection.creative.creativeId,
          ad_account_id: selection.account,
          objective: selection.objective,
          daily_budget_centimes: parseBudget(selection.budget),
          locations: selection.locations.split(',').map((value) => value.trim()),
        },
      });
    }
    if (!campaign.data || campaign.data.campaign_id !== campaignId)
      throw new ApiError('RESOURCE_NOT_FOUND', 404);
    return messageBody.parse({
      intent,
      text,
      campaign_id: campaignId,
      ...(intent === 'inspect_metrics' ? period.range : {}),
    });
  }
  async function submit() {
    if (!threadId || waiting || expired) return;
    setError(undefined);
    try {
      await assistant.send(threadId, buildMessage());
    } catch (failure) {
      setError(failure instanceof ApiError ? failure : new ApiError('VALIDATION_FAILED', 422));
    }
  }
  return (
    <>
      <PageHeader
        eyebrow="Context, then clarity"
        title="An answer, with context."
        description="Four focused requests. Saved evidence. A result you can inspect."
        action={
          <button
            className="button button-primary"
            disabled={creating}
            onClick={() => {
              void createThread();
            }}
          >
            <Plus size={17} />
            {creating ? 'Creating thread' : 'New thread'}
          </button>
        }
      />
      {error !== undefined && <ErrorState error={error} />}
      <div className="assistant-layout">
        <aside className="assistant-rail">
          <p className="eyebrow">Choose your intent</p>
          <div className="assistant-intents">
            {intents.map((value, index) => {
              const choice = choices[value];
              return (
                <button
                  type="button"
                  key={value}
                  className={`intent-choice ${intent === value ? 'intent-selected' : ''}`}
                  aria-pressed={intent === value}
                  onClick={() => setIntent(value)}
                >
                  <span className="intent-number">0{index + 1}</span>
                  <choice.icon size={20} aria-hidden="true" />
                  <strong>{choice.title}</strong>
                  <small>{choice.description}</small>
                </button>
              );
            })}
          </div>
          <div className="assistant-recents">
            <h2>Local recents</h2>
            <p className="fine-print">
              Known thread IDs in this tab’s memory. This is not complete durable history and clears
              when identity changes or the page reloads.
            </p>
            {snapshot.recents.length ? (
              <ul>
                {snapshot.recents.map((id) => (
                  <li key={id}>
                    <Link
                      to={`/assistant/${id}`}
                      aria-current={id === threadId ? 'page' : undefined}
                    >
                      Thread {shortId(id)} <ArrowRight size={13} />
                    </Link>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted">No threads opened in this tab.</p>
            )}
          </div>
        </aside>
        <div className="assistant-workbench">
          <section className="surface assistant-paper" aria-label="Saved assistant transcript">
            {!threadId ? (
              <EmptyState icon={<MessageSquare />} title="Start with a thread">
                Create a thread to save requests and responses. Campaign requests need an existing
                authorized campaign; proposal generation needs its verified integrations.
              </EmptyState>
            ) : !validThread ? (
              <EmptyState title="This thread reference is unavailable">
                Use a known thread link or create a new thread. No request with this invalid ID was
                sent.
              </EmptyState>
            ) : thread.isPending ? (
              <PageSkeleton label="Loading saved thread" />
            ) : thread.isError ? (
              <>
                <EmptyState title="This thread is unavailable">
                  It may have expired or no longer be accessible to your current identity.
                </EmptyState>
                <ErrorState error={thread.error} />
              </>
            ) : (
              <>
                <div className="section-heading">
                  <h2>Thread {shortId(threadId)}</h2>
                  <span className="fine-print">
                    {thread.data.messages.length} saved messages returned
                  </span>
                </div>
                <p className="fine-print">
                  Expires{' '}
                  <time
                    dateTime={thread.data.thread.expires_at}
                    title={thread.data.thread.expires_at}
                  >
                    {new Date(thread.data.thread.expires_at).toLocaleString(undefined, {
                      timeZone: 'UTC',
                    })}{' '}
                    UTC
                  </time>
                </p>
                {expired && (
                  <Notice title="This thread has reached its recorded expiry" kind="warning">
                    Create a new thread. The server remains authoritative about retention and
                    access.
                  </Notice>
                )}
                {!thread.data.messages.length && !attempt && (
                  <p className="assistant-empty-copy">
                    Your first request starts here. Choose a context below.
                  </p>
                )}
                <ol className="assistant-transcript">
                  {attempt &&
                    !thread.data.messages.some(
                      (message) =>
                        message.role === 'user' && message.operation_id === attempt.operationId,
                    ) && (
                      <li className="transcript-user">
                        <span className="transcript-mark" aria-hidden="true">
                          <MessageSquare size={17} />
                        </span>
                        <div>
                          <strong>You · request in this tab</strong>
                          <p className="assistant-text">{attempt.input.text}</p>
                        </div>
                      </li>
                    )}
                  {thread.data.messages.map((message) => (
                    <li key={message.message_id} className={`transcript-${message.role}`}>
                      <span className="transcript-mark" aria-hidden="true">
                        {message.role === 'assistant' ? <BrandMark /> : <MessageSquare size={17} />}
                      </span>
                      <div>
                        <strong>{message.role === 'assistant' ? 'Assistant' : 'You'}</strong>
                        <p className="assistant-text">{message.text}</p>
                        <time dateTime={message.created_at} title={message.created_at}>
                          {new Date(message.created_at).toLocaleString(undefined, {
                            timeZone: 'UTC',
                          })}{' '}
                          UTC
                        </time>
                        {message.role === 'user' && (
                          <StoredOperation threadId={threadId} operationId={message.operation_id} />
                        )}
                      </div>
                    </li>
                  ))}
                </ol>
              </>
            )}
            {attempt && (
              <div className="assistant-operation" role="status" aria-live="polite">
                <div className="section-heading">
                  <h3>
                    {attempt.phase === 'working'
                      ? attempt.operationId
                        ? 'Working on your request'
                        : 'Sending your request'
                      : attempt.phase === 'completed'
                        ? 'Operation completed'
                        : attempt.phase === 'failed'
                          ? 'Operation failed'
                          : attempt.phase === 'unknown'
                            ? 'Outcome unknown'
                            : 'Checking committed work'}
                  </h3>
                  <StatusBadge
                    value={attempt.phase.toUpperCase()}
                    namespace="Assistant operation"
                  />
                </div>
                {attempt.operationId && (
                  <p className="support-id">Operation reference: {attempt.operationId}</p>
                )}
                {attempt.display &&
                  !thread.data?.messages.some(
                    (m) => m.role === 'assistant' && m.operation_id === attempt.operationId,
                  ) && <p className="assistant-text">{attempt.display}</p>}
                {attempt.error && <ErrorState error={attempt.error} />}
                {attempt.recoveryError && <ErrorState error={attempt.recoveryError} />}
                {attempt.listening && (
                  <button
                    className="button button-secondary"
                    onClick={() => threadId && assistant.stopListening(threadId)}
                  >
                    <Square size={14} />
                    Stop listening
                  </button>
                )}
                {attempt.operationId && !attempt.listening && (
                  <button
                    className="text-button"
                    onClick={() => {
                      void assistant.recover(threadId!).catch(() => {});
                    }}
                  >
                    Check operation status
                  </button>
                )}
                {['pending', 'unknown'].includes(attempt.phase) && (
                  <p className="fine-print">
                    Closing the stream does not cancel committed server work.{' '}
                    {attempt.operationId
                      ? 'Use the durable status check; do not submit the same request with a new key.'
                      : 'No operation reference arrived. This request may have been received; there is no automatic resubmission.'}
                  </p>
                )}
                {attempt.phase === 'pending' &&
                  (attempt.recoveryError ||
                    attempt.polls >= assistantTransport.maxAutomaticPolls) && (
                    <p className="fine-print">
                      Automatic status checks are paused. Check status manually when appropriate.
                    </p>
                  )}
                {attempt.phase === 'unknown' && !attempt.operationId && !attempt.listening && (
                  <button className="text-button" onClick={() => setReplay(true)}>
                    Review replaying the same request
                  </button>
                )}
              </div>
            )}
          </section>
          {attempt?.result && <AssistantResult result={attempt.result} />}
          <section className="surface assistant-composer" aria-label="Assistant request controls">
            <h2>{choices[intent].title}</h2>
            <p className="muted">{choices[intent].description}</p>
            {intent === 'start_proposal' ? (
              <>
                {!identity.has('ads.manage') ? (
                  <Notice title="Proposal generation requires manager access">
                    Your current permission allows campaign reads; request ads.manage through your
                    platform if needed.
                  </Notice>
                ) : (
                  <ProposalContext
                    selection={selection}
                    change={(patch) => setSelection((old) => ({ ...old, ...patch }))}
                  />
                )}
                {!assistant.readiness.generation && (
                  <Notice title="Proposal generation is awaiting readiness" kind="warning">
                    Provider integration and verified AI cost controls must be ready before this
                    billed action is enabled.
                  </Notice>
                )}
              </>
            ) : (
              <>
                {!validCampaignPage ? (
                  <EmptyState
                    title="This campaign page reference is unavailable"
                    action={
                      <button className="button button-secondary" onClick={campaignPages.first}>
                        Open first campaign page
                      </button>
                    }
                  >
                    Choose an actual page from the authorized collection.
                  </EmptyState>
                ) : campaigns.isPending ? (
                  <PageSkeleton label="Loading authorized campaigns" />
                ) : campaigns.isError ? (
                  <ErrorState error={campaigns.error} />
                ) : (
                  <Field label="Authorized campaign" id="assistant-campaign">
                    <select
                      id="assistant-campaign"
                      value={campaignId ?? ''}
                      onChange={(e) => {
                        const next = new URLSearchParams(params);
                        if (e.target.value) next.set('campaign_id', e.target.value);
                        else next.delete('campaign_id');
                        setParams(next);
                      }}
                    >
                      <option value="">Choose an existing campaign</option>
                      {campaignId &&
                        !campaigns.data.items.some((item) => item.campaign_id === campaignId) &&
                        campaign.data && (
                          <option value={campaignId}>Campaign {shortId(campaignId)}</option>
                        )}
                      {campaigns.data.items.map((item) => (
                        <option key={item.campaign_id} value={item.campaign_id}>
                          Campaign {shortId(item.campaign_id)} · {item.status.toLowerCase()}
                        </option>
                      ))}
                    </select>
                  </Field>
                )}
                {campaigns.data && !campaigns.data.items.length && !campaign.data && (
                  <Notice title="No campaign available in this page">
                    Creating a thread does not create a campaign.{' '}
                    <Link className="text-link" to="/campaigns">
                      Review campaigns
                    </Link>
                  </Notice>
                )}
                {campaigns.data && (
                  <CursorControls
                    navigation={campaignPages}
                    next={campaigns.data.next_cursor}
                    pending={campaigns.isFetching}
                    label="Assistant campaign"
                  />
                )}
                {campaign.isError && <ErrorState error={campaign.error} />}
                {campaignId && !uuid.safeParse(campaignId).success && (
                  <Notice title="Campaign reference is invalid">
                    Choose an actual campaign from the authorized list.
                  </Notice>
                )}
                {intent === 'inspect_metrics' && <ReportingPeriod period={period} />}
              </>
            )}
            <form
              onSubmit={(event) => {
                event.preventDefault();
                void submit();
              }}
            >
              <Field
                label={
                  intent === 'start_proposal'
                    ? 'Seller instructions for this proposal'
                    : 'Your request'
                }
                id="assistant-text"
                help="Plain text is saved with this operation. The server applies its configured instruction length limit."
              >
                <textarea
                  id="assistant-text"
                  rows={4}
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  aria-describedby="assistant-text-help"
                />
              </Field>
              <div className="studio-actions">
                <button
                  className="button button-primary"
                  type="submit"
                  disabled={
                    !thread.data ||
                    expired ||
                    waiting ||
                    !text.trim() ||
                    (intent === 'start_proposal'
                      ? !identity.has('ads.manage') || !assistant.readiness.generation
                      : !campaign.data || (intent === 'inspect_metrics' && !period.range))
                  }
                >
                  Send focused request <ArrowRight size={16} />
                </button>
                <p className="fine-print">
                  Results arrive when the application finishes. No word-by-word token stream or
                  chat-controlled financial actions.
                </p>
              </div>
            </form>
          </section>
        </div>
      </div>
      <ConfirmDialog
        open={replay}
        onOpenChange={setReplay}
        title="Replay the same immutable request?"
        description="The prior outcome is unknown. This uses the original body and original idempotency key; it does not create a distinct logical message. The backend decides whether to return the existing operation."
        footer={
          <>
            <button className="button button-secondary" onClick={() => setReplay(false)}>
              Keep outcome unknown
            </button>
            <button
              className="button button-primary"
              onClick={() => {
                setReplay(false);
                if (threadId) {
                  try {
                    void assistant.replay(threadId).catch(() => {});
                  } catch (failure) {
                    setError(failure);
                  }
                }
              }}
            >
              Replay original request
            </button>
          </>
        }
      />
    </>
  );
}
