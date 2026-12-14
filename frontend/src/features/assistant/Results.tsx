import { Link } from 'react-router-dom';
import { ArrowUpRight } from 'lucide-react';
import { EmptyState, MoneyValue, Notice, StatusBadge } from '../../shared/ui/components';
import { previousUtcDay } from '../../shared/ui/dates';
import { AnalyticsSummary } from '../analytics/Summary';
import type { DecodedResult } from './contracts';
export function AssistantResult({ result }: { result: DecodedResult }) {
  if (result.kind === 'metrics')
    return (
      <section className="assistant-result">
        <h3>Persisted evidence</h3>
        <AnalyticsSummary row={result.value} />
        <Link
          className="text-link"
          to={`/analytics/${result.value.campaign_id}?from=${result.value.date_start}&through=${previousUtcDay(result.value.date_end)}`}
        >
          Open campaign report <ArrowUpRight size={15} />
        </Link>
      </section>
    );
  if (result.kind === 'campaign')
    return (
      <section className="assistant-result">
        <h3>Campaign context</h3>
        <dl className="fact-list">
          <div>
            <dt>Campaign</dt>
            <dd>{result.value.campaign_id}</dd>
          </div>
          <div>
            <dt>Business state</dt>
            <dd>
              <StatusBadge value={result.value.status} namespace="Campaign business state" />
            </dd>
          </div>
          <div>
            <dt>External state</dt>
            <dd>{result.value.external_status ?? 'Unavailable'}</dd>
          </div>
          <div>
            <dt>Account reference</dt>
            <dd>{result.value.ad_account_id}</dd>
          </div>
        </dl>
        <Link className="text-link" to={`/campaigns/${result.value.campaign_id}`}>
          Open campaign <ArrowUpRight size={15} />
        </Link>
      </section>
    );
  if (result.kind === 'advice')
    return (
      <section className="assistant-result">
        <h3>Saved advisory run summaries</h3>
        {!result.value.items.length ? (
          <EmptyState title="No summaries returned">
            No saved runs were returned in this result.
          </EmptyState>
        ) : (
          <ul className="assistant-advice-list">
            {result.value.items.map((item) => (
              <li key={item.run_id}>
                <span>{item.run_id}</span>
                <StatusBadge value={item.status} namespace="Advisory run" />
                <p>
                  {item.signal?.replaceAll('_', ' ').toLowerCase() ??
                    'No diagnosis signal reported'}
                </p>
              </li>
            ))}
          </ul>
        )}
        {result.value.next_cursor && (
          <p className="fine-print">
            More summaries are available in the campaign’s recommendation pages.
          </p>
        )}
        {result.campaignId && (
          <Link className="text-link" to={`/campaigns/${result.campaignId}`}>
            Open full campaign advice <ArrowUpRight size={15} />
          </Link>
        )}
        <p className="fine-print">Advice has no executable action in this workbench.</p>
      </section>
    );
  const draft = result.value;
  return (
    <section className="assistant-result assistant-proposal">
      <h3>Proposal reference, ready to inspect</h3>
      <p className="fine-print">Generation does not approve, publish or activate a campaign.</p>
      <dl className="fact-list">
        <div>
          <dt>Draft</dt>
          <dd>{draft.draft_id}</dd>
        </div>
        <div>
          <dt>Reported state</dt>
          <dd>
            <StatusBadge namespace="Proposal" value={draft.status} />
          </dd>
        </div>
        <div>
          <dt>Version</dt>
          <dd>{draft.version}</dd>
        </div>
        <div>
          <dt>Proposed daily budget</dt>
          <dd>
            <MoneyValue centimes={draft.proposal.daily_budget_centimes} />
          </dd>
        </div>
        <div>
          <dt>Objective</dt>
          <dd>{draft.proposal.objective}</dd>
        </div>
      </dl>
      <h4>{draft.proposal.headline}</h4>
      <p className="assistant-text">{draft.proposal.primary_text}</p>
      <p>{draft.proposal.explanation}</p>
      <details>
        <summary>Supplied evidence</summary>
        <ul>
          {draft.proposal.evidence.map((item, index) => (
            <li key={index}>{item}</li>
          ))}
        </ul>
      </details>
      <Notice title="Open the separate review workflow">
        This result does not supply the complete review contract or authorize a decision. Review
        availability and publication remain independently gated.
      </Notice>
      <Link className="text-link" to={`/proposals/${draft.draft_id}`}>
        Open proposal review <ArrowUpRight size={15} />
      </Link>
    </section>
  );
}
