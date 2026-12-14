import { MetricValue, Notice, StatusBadge } from '../../shared/ui/components';
import { formatDate } from '../../shared/ui/format';
import type { Metric } from '../../shared/api/schemas';
import type { Analytics } from './contracts';
export function rawMetric(value: number | null, unit: string): Metric {
  return { value, unit, status: value === null ? 'UNAVAILABLE' : 'AVAILABLE', reason: null };
}
export function Provenance({ row }: { row: Analytics }) {
  return (
    <details className="provenance">
      <summary>How to read this period · provenance and completeness</summary>
      <dl className="fact-list">
        <div>
          <dt>UTC reporting / cohort period</dt>
          <dd>
            {row.date_start} included → {row.date_end} excluded
          </dd>
        </div>
        <div>
          <dt>Performance completeness</dt>
          <dd>
            {row.performance_complete ? 'Complete' : 'Incomplete'} · {row.performance_days}{' '}
            reporting days observed
          </dd>
        </div>
        <div>
          <dt>Commerce completeness</dt>
          <dd>
            {row.commerce_complete ? 'Complete' : 'Incomplete'} · {row.commerce_days} cohort days
            observed
          </dd>
        </div>
        <div>
          <dt>Provisional status</dt>
          <dd>
            {row.provisional
              ? 'Provisional; recognized outcomes can change'
              : 'Not marked provisional'}
          </dd>
        </div>
        <div>
          <dt>Performance observation · UTC</dt>
          <dd>{row.performance_observed_at ?? 'Unavailable'}</dd>
        </div>
        <div>
          <dt>Commerce observation · UTC</dt>
          <dd>{row.commerce_observed_at ?? 'Unavailable'}</dd>
        </div>
        <div>
          <dt>Reporting basis</dt>
          <dd>{row.reporting_basis}</dd>
        </div>
        <div>
          <dt>Cohort basis</dt>
          <dd>{row.cohort_basis}</dd>
        </div>
        <div>
          <dt>Provider reporting timezones</dt>
          <dd>{row.reporting_timezones.join(', ') || 'Unavailable'}</dd>
        </div>
        <div>
          <dt>Period alignment</dt>
          <dd>
            {row.period_alignment_available
              ? 'Available'
              : 'Unavailable; spend and commerce periods cannot be assumed aligned'}
          </dd>
        </div>
        <div>
          <dt>Formula version</dt>
          <dd>{row.formula_version}</dd>
        </div>
        <div>
          <dt>Attribution rules</dt>
          <dd>{row.attribution_rule_versions.join(', ') || 'Unavailable'}</dd>
        </div>
        <div>
          <dt>Source versions</dt>
          <dd>{row.source_versions.join(', ') || 'Unavailable'}</dd>
        </div>
        <div>
          <dt>Configuration versions</dt>
          <dd>{row.configuration_versions.join(', ') || 'Unavailable'}</dd>
        </div>
      </dl>
      <p className="fine-print">
        Observation times describe the retained evidence, not present-time freshness. Delivery lags
        change recognized commerce outcomes. Meta purchases are informational, never delivered
        orders.
      </p>
    </details>
  );
}
export function AnalyticsSummary({ row }: { row: Analytics }) {
  const cards: [string, Metric, string][] = [
    [
      'Delivered-order ROAS',
      row.metrics.delivered_order_roas,
      'Authoritative delivered-order metric when available.',
    ],
    [
      'Estimated contribution',
      row.metrics.estimated_contribution_centimes,
      'Captured delivery-cost assumption; not accounting net profit.',
    ],
    [
      'Advertising spend',
      rawMetric(row.spend_centimes, 'centimes'),
      'Provider reporting-day evidence.',
    ],
    [
      'Meta-reported ROAS',
      row.metrics.meta_roas,
      'Informational only; not delivered profitability.',
    ],
  ];
  return (
    <>
      <div className="report-metrics">
        {cards.map(([title, metric, note]) => (
          <article className="metric-card" key={title}>
            <h2>{title}</h2>
            <MetricValue metric={metric} />
            <p>{note}</p>
          </article>
        ))}
      </div>
      {row.provisional && (
        <Notice title="This period is provisional" kind="warning">
          Delivery outcomes can arrive later. Read completeness and observation times before judging
          performance.
        </Notice>
      )}
      {!row.period_alignment_available && (
        <Notice title="Reporting periods are not aligned" kind="warning">
          Provider reporting days and commerce cohorts cannot support every profitability
          comparison. Retain each supplied availability reason.
        </Notice>
      )}
      <section className="surface detail-surface section-gap">
        <div className="section-heading">
          <h2>Delivery, with its context.</h2>
          <StatusBadge value={row.provisional ? 'PROVISIONAL' : 'OBSERVED'} namespace="Period" />
        </div>
        <p className="muted">
          These tracked campaign-interaction cohorts can overlap lifecycle stages. Counts are not a
          mutually exclusive funnel distribution.
        </p>
        <div className="commerce-grid">
          {Object.entries(row.commerce).map(([name, count]) => (
            <div key={name}>
              <span>{name.replaceAll('_', ' ')}</span>
              <MetricValue metric={rawMetric(count, 'orders')} />
            </div>
          ))}
        </div>
        <div className="secondary-metrics">
          <div>
            <h3>Cancellation rate</h3>
            <MetricValue metric={row.metrics.cancellation_rate_pct} />
            <p>
              Denominator: {row.commerce.confirmation_eligible ?? 'unavailable'}{' '}
              confirmation-eligible orders.
            </p>
          </div>
          <div>
            <h3>Return / refusal rate</h3>
            <MetricValue metric={row.metrics.return_rate_pct} />
            <p>
              Denominator: {row.commerce.delivery_attempted ?? 'unavailable'} delivery-attempted
              orders.
            </p>
          </div>
        </div>
        <dl className="fact-list">
          {(
            [
              ['Cost per delivered order', row.metrics.cost_per_delivered_order],
              ['Net recognized revenue', row.metrics.net_revenue_centimes],
              ['Estimated delivery cost', row.metrics.delivery_cost_centimes],
              ['Recognized COGS', row.metrics.cogs_centimes],
              ['Estimated breakeven delivered ROAS', row.metrics.breakeven_delivered_roas],
              ['Impressions', rawMetric(row.impressions, 'impressions')],
              ['Clicks', rawMetric(row.clicks, 'clicks')],
              ['Meta purchases · informational', rawMetric(row.meta_purchases, 'purchases')],
            ] as [string, Metric][]
          ).map(([title, metric]) => (
            <div key={title}>
              <dt>{title}</dt>
              <dd>
                <MetricValue metric={metric} />
              </dd>
            </div>
          ))}
        </dl>
        <Provenance row={row} />
      </section>
    </>
  );
}
export function periodLabel(row: Analytics) {
  return `${formatDate(`${row.date_start}T00:00:00Z`)} → ${row.date_end} exclusive`;
}
