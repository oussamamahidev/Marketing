import { useId, useState } from 'react';
import { MetricValue, EmptyState } from '../../shared/ui/components';
import { metricDisplay, formatDecimal } from '../../shared/ui/metrics';
import { nextUtcDay } from '../../shared/ui/dates';
import { useDisplayLocale } from '../../app/context';
import type { Metric } from '../../shared/api/schemas';
import type { Analytics } from './contracts';
import { rawMetric } from './Summary';
interface Point {
  day: string;
  value: number;
  estimated: boolean;
}
export interface Series {
  name: string;
  color: string;
  metric(row: Analytics): Metric;
}
export function segments(rows: Analytics[], read: (row: Analytics) => Metric) {
  const result: Point[][] = [];
  let current: Point[] = [];
  let previous: string | undefined;
  for (const row of rows) {
    const metric = read(row);
    if (previous && nextUtcDay(previous) !== row.date_start) {
      if (current.length) result.push(current);
      current = [];
    }
    if (
      metric.status === 'UNAVAILABLE' ||
      metric.value === null ||
      typeof metric.value !== 'number' ||
      !Number.isSafeInteger(metric.value)
    ) {
      if (current.length) result.push(current);
      current = [];
    } else
      current.push({
        day: row.date_start,
        value: metric.value,
        estimated: metric.status === 'ESTIMATED',
      });
    previous = row.date_start;
  }
  if (current.length) result.push(current);
  return result;
}
function Plot({
  rows,
  series,
  title,
  unit,
}: {
  rows: Analytics[];
  series: Series[];
  title: string;
  unit: 'MAD' | 'count';
}) {
  const id = useId(),
    locale = useDisplayLocale();
  const [active, setActive] = useState<string>();
  const lines = series.map((item) => ({ ...item, segments: segments(rows, item.metric) }));
  const points = lines.flatMap((line) => line.segments.flat());
  if (!points.length)
    return (
      <section className="trend-panel">
        <h3>{title}</h3>
        <EmptyState title="No suitable observations to plot">
          Unavailable values remain gaps. The daily table retains their reasons.
        </EmptyState>
      </section>
    );
  const values = points.map((p) => (unit === 'MAD' ? p.value / 100 : p.value));
  const low = Math.min(0, ...values),
    high = Math.max(0, ...values),
    extent = high - low || 1;
  const first = rows[0]!.date_start,
    last = rows.at(-1)!.date_start;
  const origin = Date.parse(`${first}T00:00:00Z`),
    duration = Date.parse(`${last}T00:00:00Z`) - origin || 1;
  const x = (day: string) => 52 + ((Date.parse(`${day}T00:00:00Z`) - origin) / duration) * 576;
  const y = (value: number) =>
    210 - (((unit === 'MAD' ? value / 100 : value) - low) / extent) * 164;
  return (
    <section className="trend-panel">
      <div className="section-heading">
        <h3 id={id}>{title}</h3>
        <span className="muted">{unit} · UTC daily dates · this page</span>
      </div>
      <ul className="plot-legend">
        {series.map((s) => (
          <li key={s.name}>
            <span style={{ backgroundColor: s.color }} aria-hidden="true" />
            {s.name}
          </li>
        ))}
      </ul>
      <div
        className="plot-viewport"
        tabIndex={0}
        aria-label={`${title} plot, scroll horizontally if needed`}
      >
        <svg viewBox="0 0 680 260" aria-labelledby={id} className="trend-svg" role="group">
          <line x1="52" x2="628" y1={y(0)} y2={y(0)} className="plot-rule" />
          <text x="10" y="48">
            {formatDecimal(high.toFixed(unit === 'MAD' ? 2 : 0), locale)}
          </text>
          <text x="10" y="214">
            {formatDecimal(low.toFixed(unit === 'MAD' ? 2 : 0), locale)}
          </text>
          <text x="52" y="247">
            {first}
          </text>
          <text x="628" y="247" textAnchor="end">
            {last}
          </text>
          {lines.map((line) => (
            <g key={line.name}>
              {line.segments.map((segment, index) => (
                <g key={index}>
                  <polyline
                    points={segment.map((p) => `${x(p.day)},${y(p.value)}`).join(' ')}
                    fill="none"
                    stroke={line.color}
                    strokeWidth="2.5"
                    strokeDasharray={segment.some((p) => p.estimated) ? '5 4' : undefined}
                  />
                  {segment.map((p) => {
                    const text = `${p.day} UTC · ${line.name}: ${metricDisplay(rawMetric(p.value, unit === 'MAD' ? 'centimes' : 'count'), locale)}${p.estimated ? ' · estimated' : ''}`;
                    return (
                      <circle
                        key={p.day}
                        cx={x(p.day)}
                        cy={y(p.value)}
                        r="5"
                        fill={line.color}
                        tabIndex={0}
                        role="img"
                        aria-label={text}
                        onFocus={() => setActive(text)}
                        onMouseEnter={() => setActive(text)}
                      >
                        <title>{text}</title>
                      </circle>
                    );
                  })}
                </g>
              ))}
            </g>
          ))}
        </svg>
      </div>
      <output className="plot-tooltip" aria-live="polite">
        {active ??
          'Focus or point to an observation for its exact value. Missing days break the line.'}
      </output>
    </section>
  );
}
export function DailyTrends({ rows }: { rows: Analytics[] }) {
  return (
    <section className="surface report-trends">
      <h2>A period, day by day.</h2>
      <p className="muted">
        Daily API observations only. No cumulative-observation summing or ratio averaging. Dashed
        lines identify estimates; unavailable days are gaps.
      </p>
      <Plot
        rows={rows}
        title="Advertising spend"
        unit="MAD"
        series={[
          {
            name: 'Spend',
            color: 'var(--forest)',
            metric: (r) => rawMetric(r.spend_centimes, 'centimes'),
          },
        ]}
      />
      <Plot
        rows={rows}
        title="Provider reach and response"
        unit="count"
        series={[
          {
            name: 'Impressions',
            color: 'var(--chart-purple)',
            metric: (r) => rawMetric(r.impressions, 'impressions'),
          },
          {
            name: 'Clicks',
            color: 'var(--chart-blue)',
            metric: (r) => rawMetric(r.clicks, 'clicks'),
          },
        ]}
      />
      <Plot
        rows={rows}
        title="Estimated contribution"
        unit="MAD"
        series={[
          {
            name: 'Estimated contribution',
            color: 'var(--forest)',
            metric: (r) => r.metrics.estimated_contribution_centimes,
          },
        ]}
      />
      <div className="table-scroll" tabIndex={0} aria-label="Daily reporting table">
        <table>
          <caption>Daily observations · UTC half-open days · current page only</caption>
          <thead>
            <tr>
              {[
                'UTC day',
                'Spend · MAD',
                'Impressions',
                'Clicks',
                'Delivered ROAS',
                'Estimated contribution · MAD',
                'Period',
              ].map((label) => (
                <th key={label} scope="col">
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.date_start}>
                <th scope="row">{r.date_start}</th>
                <td>
                  <MetricValue metric={rawMetric(r.spend_centimes, 'centimes')} />
                </td>
                <td>
                  <MetricValue metric={rawMetric(r.impressions, 'impressions')} />
                </td>
                <td>
                  <MetricValue metric={rawMetric(r.clicks, 'clicks')} />
                </td>
                <td>
                  <MetricValue metric={r.metrics.delivered_order_roas} />
                </td>
                <td>
                  <MetricValue metric={r.metrics.estimated_contribution_centimes} />
                </td>
                <td>
                  {r.provisional ? 'Provisional' : 'Observed'}
                  {!r.performance_complete || !r.commerce_complete ? ' · incomplete' : ''}
                  <details>
                    <summary>Observation times</summary>Performance:{' '}
                    {r.performance_observed_at ?? 'Unavailable'}
                    <br />
                    Commerce: {r.commerce_observed_at ?? 'Unavailable'}
                  </details>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
