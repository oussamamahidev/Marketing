import { useSearchParams } from 'react-router-dom';
import { Field, Notice } from './components';
import { reportingRange, todayUtc } from './dates';
export function useReportingPeriod() {
  const [params, setParams] = useSearchParams();
  const from = params.get('from') ?? todayUtc(),
    through = params.get('through') ?? todayUtc();
  const range = reportingRange(from, through);
  function change(name: 'from' | 'through', value: string) {
    const next = new URLSearchParams(params);
    next.set(name, value);
    for (const cursor of ['cursor', 'day_cursor', 'recommendation_cursor']) next.delete(cursor);
    setParams(next);
  }
  return { from, through, range, change };
}
export function ReportingPeriod({ period }: { period: ReturnType<typeof useReportingPeriod> }) {
  return (
    <div className="report-period">
      <Field id="report-from" label="From date (UTC, inclusive)">
        <input
          id="report-from"
          type="date"
          value={period.from}
          onChange={(e) => period.change('from', e.target.value)}
        />
      </Field>
      <Field id="report-through" label="Through date (UTC, inclusive)">
        <input
          id="report-through"
          type="date"
          value={period.through}
          onChange={(e) => period.change('through', e.target.value)}
        />
      </Field>
      {period.range ? (
        <p className="fine-print">
          UTC half-open API period: {period.range.date_start} included → {period.range.date_end}{' '}
          excluded. Delivery lags can change recognized outcomes.
        </p>
      ) : (
        <Notice title="Invalid reporting period" kind="warning">
          Choose valid UTC dates with the end on or after the start. No reporting request is sent.
        </Notice>
      )}
    </div>
  );
}
