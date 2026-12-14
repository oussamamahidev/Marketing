import { useState, useSyncExternalStore } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { useRuntime, useScope, useDisplayLocale } from '../../app/context';
import {
  ConfirmDialog,
  ErrorState,
  MoneyValue,
  Notice,
  PageSkeleton,
  StatusBadge,
  EmptyState,
} from '../../shared/ui/components';
import { ReportingPeriod, useReportingPeriod } from '../../shared/ui/ReportingPeriod';
import { CursorControls, useCursor } from '../../shared/ui/CursorControls';
import { metricDisplay } from '../../shared/ui/metrics';
import { analysisKey } from '../campaigns/operations';
import type { AnalysisRun } from './contracts';
export function DiagnosisCard({ run }: { run: AnalysisRun }) {
  const locale = useDisplayLocale();
  const diagnosis = run.diagnosis;
  return (
    <article className="surface diagnosis-card">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Advisory diagnosis / {run.run_id}</p>
          <h3>
            {run.status === 'RUNNING'
              ? 'Analysis is running'
              : run.status === 'FAILED'
                ? 'Analysis failed'
                : run.status === 'INSUFFICIENT_DATA'
                  ? 'Insufficient evidence for a diagnosis'
                  : 'Evidence, before advice.'}
          </h3>
        </div>
        <StatusBadge value={run.status} namespace="Analysis run" />
      </div>
      <p className="fine-print">
        Requested: {run.requested_at} · executable: false. Suggestions cannot authorize Meta
        changes.
      </p>
      {run.status === 'FAILED' && (
        <p>
          The public run response supplies no failure code. Review available server/support
          evidence.
        </p>
      )}
      {run.status === 'RUNNING' && (
        <p>Observe the existing recommendations collection. There is no by-run status endpoint.</p>
      )}
      {diagnosis && (
        <>
          <p className="diagnosis-summary">{diagnosis.summary}</p>
          <p>
            Signal: {diagnosis.signal.replaceAll('_', ' ')} · Confidence:{' '}
            {diagnosis.confidence.toLowerCase()}
          </p>
          <ul>
            {diagnosis.caveats.map((text, i) => (
              <li key={i}>{text}</li>
            ))}
          </ul>
          {diagnosis.likely_causes.map((cause, i) => (
            <section key={i}>
              <h4>Likely cause · {cause.signal.replaceAll('_', ' ')}</h4>
              <p>{cause.statement}</p>
              <p className="fine-print">Evidence references: {cause.evidence_ids.join(', ')}</p>
            </section>
          ))}
          <div className="advice-grid">
            {diagnosis.recommendations.map((advice, i) => (
              <section key={i} className="advice-paper">
                <h4>{advice.type.replaceAll('_', ' ')}</h4>
                <p>
                  Advisory only · {advice.confidence.toLowerCase()} confidence ·{' '}
                  {advice.requires_approval
                    ? 'Approval required for any future financial change'
                    : 'No executable action supplied'}
                </p>
                {advice.suggested_change && (
                  <p>
                    Suggested daily budget:{' '}
                    <MoneyValue centimes={advice.suggested_change.daily_budget_centimes} />
                  </p>
                )}
                <ul>
                  {advice.caveats.map((text, j) => (
                    <li key={j}>{text}</li>
                  ))}
                </ul>
                <p className="fine-print">
                  Grounded references: {advice.evidence.map((e) => e.id).join(', ')}
                </p>
              </section>
            ))}
          </div>
          <details className="provenance">
            <summary>Returned diagnosis evidence</summary>
            <div className="table-scroll" tabIndex={0} aria-label="Diagnosis evidence table">
              <table>
                <caption>Server-returned aggregate evidence; no customer/order records</caption>
                <thead>
                  <tr>
                    <th>Reference</th>
                    <th>Value and unit</th>
                    <th>Availability / reason</th>
                    <th>Exact metadata</th>
                  </tr>
                </thead>
                <tbody>
                  {diagnosis.evidence.map((e, i) => (
                    <tr key={i}>
                      <th scope="row">{e.id}</th>
                      <td>
                        {e.status === 'UNAVAILABLE' || e.value === null
                          ? 'Unavailable'
                          : typeof e.value === 'string' && e.value.includes('/')
                            ? `${e.value} ${e.unit}`
                            : metricDisplay(
                                { value: e.value, unit: e.unit, status: e.status, reason: null },
                                locale,
                              )}
                      </td>
                      <td>
                        {e.status.toLowerCase()} · {e.reason ?? 'No reason supplied'}
                      </td>
                      <td>
                        {e.numerator != null && e.denominator != null
                          ? `${e.numerator} / ${e.denominator} ${e.unit}`
                          : 'Not supplied'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
      <details className="provenance">
        <summary>Run provenance and returned snapshot</summary>
        <dl className="fact-list">
          <div>
            <dt>Prompt version</dt>
            <dd>{run.prompt_version}</dd>
          </div>
          <div>
            <dt>Model versions</dt>
            <dd>{run.model_versions.join(', ') || 'Not supplied'}</dd>
          </div>
          <div>
            <dt>Evidence digest</dt>
            <dd>{run.evidence_digest ?? 'Not supplied'}</dd>
          </div>
        </dl>
        {run.evidence_snapshot ? (
          <pre className="evidence-snapshot">{JSON.stringify(run.evidence_snapshot, null, 2)}</pre>
        ) : (
          <p>No evidence snapshot is available in this response.</p>
        )}
        <p className="fine-print">
          Returned aggregate snapshot only. No additional evidence-ID or raw-order endpoint is
          called.
        </p>
      </details>
      <Link className="text-link" to="/campaigns/new">
        Start a new proposal with fresh selection and review →
      </Link>
    </article>
  );
}
export function Recommendations({ campaignId }: { campaignId: string }) {
  const { monitoring, identity } = useRuntime();
  const scope = useScope(),
    period = useReportingPeriod(),
    navigation = useCursor('recommendation_cursor');
  const [confirm, setConfirm] = useState(false),
    [error, setError] = useState<unknown>();
  const state = useSyncExternalStore(monitoring.subscribe, monitoring.getSnapshot);
  const operation = period.range
    ? state.analyses.get(analysisKey(campaignId, period.range))
    : undefined;
  const query = useQuery({
    queryKey: [...scope, 'recommendations', campaignId, navigation.cursor ?? null],
    queryFn: ({ signal }) => monitoring.api.recommendations(campaignId, navigation.cursor, signal),
  });
  const current = operation?.result;
  const visible = current
    ? query.data?.items.find((run) => run.run_id === current.run_id)
    : undefined;
  async function analyze() {
    if (!period.range) return;
    setError(undefined);
    try {
      await monitoring.analyze(campaignId, period.range);
    } catch (failure) {
      setError(failure);
    } finally {
      setConfirm(false);
      await query.refetch();
    }
  }
  return (
    <section className="recommendations section-gap">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Campaign diagnosis</p>
          <h2>A considered next step.</h2>
        </div>
        <button
          className="button button-secondary"
          onClick={() => {
            void query.refetch();
          }}
        >
          Refresh recommendations
        </button>
      </div>
      <p className="muted">
        Existing runs below belong to this campaign; the collection has no date filter. New analysis
        uses the explicit period and may incur LLM cost.
      </p>
      <ReportingPeriod period={period} />
      {!monitoring.readiness.analysis && (
        <Notice title="Paid diagnosis is awaiting readiness" kind="warning">
          Provider/context composition and verified AI cost controls are prerequisites. Reading
          saved advice remains available.
        </Notice>
      )}
      <button
        className="button button-primary"
        disabled={
          !monitoring.readiness.analysis ||
          !identity.has('ads.manage') ||
          !identity.has('ads.read') ||
          !period.range ||
          !!operation
        }
        onClick={() => setConfirm(true)}
      >
        Request analysis
      </button>
      {operation && (
        <p className="fine-print">
          Analysis operation reference: {operation.reference} · {operation.phase}. This period
          reuses one logical request.
        </p>
      )}
      {operation?.phase === 'unknown' && (
        <Notice title="Analysis outcome is unknown" kind="warning">
          A metered run may have started. Refresh the exposed collection; no automatic retry or new
          key is sent.
        </Notice>
      )}
      {!!error && <ErrorState error={error} />}
      {current && !visible && (
        <>
          <DiagnosisCard run={current} />
          {current.status === 'RUNNING' && (
            <Notice title="Run not present in this page">
              Its current status is unavailable from this page. Browse existing collection pages or
              refresh; no status URL is invented.
            </Notice>
          )}
        </>
      )}
      {query.isPending ? (
        <PageSkeleton label="Loading saved campaign diagnoses" />
      ) : query.isError ? (
        <ErrorState
          error={query.error}
          retry={() => {
            void query.refetch();
          }}
        />
      ) : query.data.items.length ? (
        query.data.items.map((run) => <DiagnosisCard key={run.run_id} run={run} />)
      ) : (
        <EmptyState title="No saved diagnosis in this page">
          Analysis is explicit and metered. No result is fabricated for an empty collection.
        </EmptyState>
      )}
      <CursorControls
        navigation={navigation}
        next={query.data?.next_cursor}
        pending={query.isFetching}
        label="Recommendation"
      />
      <ConfirmDialog
        open={confirm}
        onOpenChange={setConfirm}
        title="Request a metered diagnosis?"
        description="This sends a new analysis only after your confirmation. Advice cannot execute campaign changes."
        footer={
          <>
            <button className="button button-secondary" onClick={() => setConfirm(false)}>
              Cancel
            </button>
            <button
              className="button button-primary"
              disabled={operation?.phase === 'sending'}
              onClick={() => {
                void analyze();
              }}
            >
              Confirm analysis
            </button>
          </>
        }
      >
        {period.range && (
          <p>
            UTC: {period.range.date_start} included → {period.range.date_end} excluded.
          </p>
        )}
        <p>Campaign reference: {campaignId}</p>
      </ConfirmDialog>
    </section>
  );
}
