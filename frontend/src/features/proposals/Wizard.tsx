import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useBeforeUnload, useBlocker, useNavigate } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Feather, ShieldCheck } from 'lucide-react';
import { useRuntime } from '../../app/context';
import { useAdAccounts } from '../meta/queries';
import { CatalogSelectors } from '../catalog/Selectors';
import {
  ConfirmDialog,
  ErrorState,
  Field,
  MoneyValue,
  Notice,
  PageHeader,
  PageSkeleton,
} from '../../shared/ui/components';
import { parseBudget } from '../../shared/ui/format';
import { ApiError } from '../../shared/api/errors';
import { generateBody, objective } from './contracts';
import { useWorkspace } from './hooks';
function requestedAmount(value: string) {
  try {
    return parseBudget(value);
  } catch {
    return undefined;
  }
}
const chapters = ['Account', 'Product & creative', 'Direction', 'Review'];
export function Wizard() {
  const { proposals } = useRuntime();
  const state = useWorkspace();
  const accounts = useAdAccounts();
  const navigate = useNavigate();
  const [restart, setRestart] = useState(false);
  const [contextOpen, setContextOpen] = useState(() => window.innerWidth > 900);
  const [error, setError] = useState<string>();
  const heading = useRef<HTMLHeadingElement>(null);
  const { input, step, generation } = state;
  const blocker = useBlocker(
    ({ currentLocation, nextLocation }) =>
      state.dirty && currentLocation.pathname !== nextLocation.pathname,
  );
  useBeforeUnload(
    useCallback(
      (event) => {
        if (state.dirty) {
          event.preventDefault();
          event.returnValue = '';
        }
      },
      [state.dirty],
    ),
  );
  useEffect(() => {
    heading.current?.focus();
  }, [step]);
  const requestedBudget = requestedAmount(input.budget);
  const account = accounts.data?.find((item) => item.external_account_id === input.account);
  const accountReady = !!account && account.currency === 'MAD' && account.is_active;
  const referencesReady =
    accountReady &&
    !!input.product &&
    !!input.creative &&
    input.creative.productId === input.product.productId;
  function advance() {
    setError(undefined);
    if (step === 0 && !accountReady) {
      setError('Select an active MAD account.');
      return;
    }
    if (step === 1 && !referencesReady) {
      setError('Select an authorized product and its creative.');
      return;
    }
    proposals.step(step + 1);
  }
  async function generate() {
    if (!referencesReady || generation) return;
    try {
      const body = generateBody.parse({
        product_id: input.product!.productId,
        creative_id: input.creative!.creativeId,
        ad_account_id: input.account,
        objective: input.objective,
        daily_budget_centimes: parseBudget(input.budget),
        locations: input.locations.split(',').map((item) => item.trim()),
        instructions: input.instructions,
      });
      const result = await proposals.generate(body);
      void navigate(`/proposals/${result.draft_id}`);
    } catch (failure) {
      if (!(failure instanceof ApiError))
        setError('Enter a positive exact MAD amount and at least one location.');
    }
  }
  return (
    <>
      <PageHeader
        eyebrow="Campaign studio / A new proposal"
        title="An idea, with intention."
        description="Choose your context. Set a direction. Review what the server actually returns."
        action={
          <Link className="text-link" to="/proposals">
            Saved proposals <ArrowRight size={15} />
          </Link>
        }
      />
      <div className="studio-layout">
        <aside className="chapter-rail" aria-label="Proposal chapters">
          <ol>
            {chapters.map((label, index) => (
              <li
                className={`chapter ${step === index ? 'chapter-current' : ''}`}
                key={label}
                aria-current={step === index ? 'step' : undefined}
              >
                <span>{String(index + 1).padStart(2, '0')}</span>
                <div>
                  <h2>{label}</h2>
                  <p>
                    {index === 3 ? 'The saved server result.' : 'Your input, held in this session.'}
                  </p>
                </div>
              </li>
            ))}
          </ol>
        </aside>
        <section className="surface studio-form" aria-labelledby="studio-chapter">
          <p className="eyebrow">Chapter {String(step + 1).padStart(2, '0')}</p>
          <h2 id="studio-chapter" tabIndex={-1} ref={heading}>
            {chapters[step]}
          </h2>
          {step === 0 && (
            <>
              <p className="muted">Your platform must authorize an active account in MAD.</p>
              {accounts.isPending ? (
                <PageSkeleton label="Loading authorized accounts" />
              ) : accounts.isError ? (
                <ErrorState
                  error={accounts.error}
                  retry={() => {
                    void accounts.refetch();
                  }}
                />
              ) : (
                <Field label="Advertising account" id="studio-account">
                  <select
                    id="studio-account"
                    value={input.account}
                    onChange={(event) => proposals.setInput({ account: event.target.value })}
                  >
                    <option value="">Choose an account</option>
                    {accounts.data?.map((item) => (
                      <option
                        key={item.external_account_id}
                        value={item.external_account_id}
                        disabled={!item.is_active || item.currency !== 'MAD'}
                      >
                        {item.name} · {item.currency}
                        {!item.is_active ? ' · inactive' : ''}
                      </option>
                    ))}
                  </select>
                </Field>
              )}
              {!accounts.isPending &&
                !accounts.isError &&
                !accounts.data?.some((item) => item.is_active && item.currency === 'MAD') && (
                  <Notice title="A compatible account is needed">
                    Review your platform account access. Currency conversion is unavailable.
                  </Notice>
                )}
            </>
          )}
          {step === 1 && (
            <CatalogSelectors
              selectedProductId={input.product?.productId ?? null}
              selectedCreativeId={input.creative?.creativeId}
              onProduct={(product) => proposals.setInput({ product, creative: undefined })}
              onCreative={(creative) => proposals.setInput({ creative })}
            />
          )}
          {step === 2 && (
            <>
              <div className="studio-fields">
                <Field id="studio-objective" label="Objective">
                  <select
                    id="studio-objective"
                    value={input.objective}
                    onChange={(event) =>
                      proposals.setInput({ objective: objective.parse(event.target.value) })
                    }
                  >
                    <option value="SALES">Sales</option>
                    <option value="TRAFFIC">Traffic</option>
                    <option value="LEADS">Leads</option>
                  </select>
                </Field>
                <Field
                  id="studio-budget"
                  label="Daily budget (MAD)"
                  help="Enter up to two decimal places. The backend applies budget and eligibility policy."
                >
                  <input
                    id="studio-budget"
                    inputMode="decimal"
                    value={input.budget}
                    onChange={(event) => proposals.setInput({ budget: event.target.value })}
                    aria-describedby="studio-budget-help"
                  />
                </Field>
              </div>
              <Field
                id="studio-locations"
                label="Target locations"
                help="Comma-separated locations; MA is the server’s default."
              >
                <input
                  id="studio-locations"
                  value={input.locations}
                  onChange={(event) => proposals.setInput({ locations: event.target.value })}
                  aria-describedby="studio-locations-help"
                />
              </Field>
              <Field
                id="studio-instructions"
                label="Seller instructions"
                help="These instructions are part of the approval review. The server applies its length limit."
              >
                <textarea
                  id="studio-instructions"
                  rows={5}
                  value={input.instructions}
                  onChange={(event) => proposals.setInput({ instructions: event.target.value })}
                  aria-describedby="studio-instructions-help"
                />
              </Field>
              <Notice title="Generation creates a saved proposal">
                The server may adjust the strategy. Review its returned account, amount, targeting
                and copy before requesting approval.
              </Notice>
              {!proposals.readiness.generation && (
                <div className="section-gap">
                  <Notice title="AI generation is awaiting readiness" kind="warning">
                    Provider setup and verified AI cost controls must be completed before paid
                    generation becomes available. Your inputs remain in session memory.
                  </Notice>
                </div>
              )}
            </>
          )}
          {error && (
            <p className="field-error" role="alert">
              {error}
            </p>
          )}
          {generation?.phase === 'sending' && (
            <div role="status" className="generation-wait">
              <Feather aria-hidden="true" />
              <p>Waiting for the saved proposal.</p>
              <button className="text-button" onClick={() => proposals.stopWaiting()}>
                Stop waiting
              </button>
            </div>
          )}
          {generation?.error && (
            <>
              <ErrorState error={generation.error} />
              {generation.phase === 'unknown' && (
                <Notice title="Generation outcome is unknown" kind="warning">
                  Stopping the request does not cancel server generation. Check saved proposals;
                  there is no generation-status lookup or automatic retry.
                </Notice>
              )}
              <button
                className="button button-secondary"
                onClick={() => {
                  setRestart(true);
                }}
              >
                Start a distinct proposal
              </button>
            </>
          )}
          <div className="studio-actions">
            {step > 0 && (
              <button
                className="button button-secondary"
                disabled={!!generation}
                onClick={() => proposals.step(step - 1)}
              >
                <ArrowLeft size={16} />
                Back
              </button>
            )}
            {step < 2 ? (
              <button className="button button-primary" onClick={advance}>
                Continue <ArrowRight size={16} />
              </button>
            ) : (
              <button
                className="button button-featured"
                disabled={!referencesReady || !proposals.readiness.generation || !!generation}
                onClick={() => {
                  void generate();
                }}
              >
                <Feather size={17} />
                Generate proposal
              </button>
            )}
          </div>
        </section>
        <details
          className="studio-context"
          open={contextOpen}
          onToggle={(event) => setContextOpen(event.currentTarget.open)}
        >
          <summary>Context at a glance</summary>
          <dl className="fact-list">
            <div>
              <dt>Account</dt>
              <dd>{account?.name ?? 'Not selected'}</dd>
            </div>
            <div>
              <dt>Product</dt>
              <dd>{input.product?.title ?? 'Not selected'}</dd>
            </div>
            <div>
              <dt>Creative</dt>
              <dd>{input.creative?.title ?? 'Not selected'}</dd>
            </div>
            <div>
              <dt>Requested budget</dt>
              <dd>
                {requestedBudget === undefined ? (
                  'Not entered'
                ) : (
                  <MoneyValue centimes={requestedBudget} />
                )}
              </dd>
            </div>
          </dl>
          <p className="fine-print">
            <ShieldCheck size={16} />
            Saved AI output becomes the review source.
          </p>
        </details>
      </div>
      <ConfirmDialog
        open={restart}
        onOpenChange={setRestart}
        title="Start a distinct proposal?"
        description="Any earlier generation may still finish on the server. This starts a separate logical action and does not edit or delete it."
        footer={
          <>
            <button className="button button-secondary" onClick={() => setRestart(false)}>
              Keep this attempt
            </button>
            <button
              className="button button-primary"
              onClick={() => {
                proposals.newProposal();
                setError(undefined);
                setRestart(false);
              }}
            >
              Start new proposal
            </button>
          </>
        }
      />
      <ConfirmDialog
        open={blocker.state === 'blocked'}
        onOpenChange={(open) => {
          if (!open && blocker.state === 'blocked') blocker.reset();
        }}
        title="Leave this unsaved input?"
        description="The input is held only in this identity’s memory. No server draft has been saved by this form."
        footer={
          <>
            <button
              className="button button-secondary"
              onClick={() => {
                if (blocker.state === 'blocked') blocker.reset();
              }}
            >
              Keep working
            </button>
            <button
              className="button button-primary"
              onClick={() => {
                proposals.discardInput();
                if (blocker.state === 'blocked') blocker.proceed();
              }}
            >
              Leave this page
            </button>
          </>
        }
      />
    </>
  );
}
