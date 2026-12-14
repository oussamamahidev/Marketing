import { describe, it, expect } from 'vitest';
import { reportingRange, nextUtcDay, utcInstant, todayUtc } from '../../shared/ui/dates';
import { metricDisplay, formatDecimal } from '../../shared/ui/metrics';
import { analyticsSchema } from './contracts';
import { segments } from './Trends';
import { rawMetric } from './Summary';
import { daily, report } from '../../test/monitoringFixtures';
describe('UTC periods and sourced metrics', () => {
  it.each(['2026-03-08', '2026-11-01', '2026-10-25', '2028-02-29'])(
    'uses calendar days across timezone/DST boundaries: %s',
    (day) => {
      const original = process.env.TZ;
      try {
        process.env.TZ = 'America/Los_Angeles';
        const west = reportingRange(day, day);
        process.env.TZ = 'Africa/Casablanca';
        expect(reportingRange(day, day)).toEqual(west);
        expect(west?.date_end).toBe(nextUtcDay(day));
      } finally {
        process.env.TZ = original;
      }
    },
  );
  it('handles UTC year rollover and local dates without local-midnight arithmetic', () => {
    expect(reportingRange('2026-12-31', '2026-12-31')).toEqual({
      date_start: '2026-12-31',
      date_end: '2027-01-01',
    });
    expect(todayUtc(new Date('2026-10-01T23:30:00-07:00'))).toBe('2026-10-02');
    expect(utcInstant('2026-10-01T09:30')).toBe('2026-10-01T09:30:00.000Z');
  });
  it.each([
    ['2026-02-30', '2026-03-01'],
    ['2026-10-03', '2026-10-01'],
    ['', '2026-10-01'],
  ])('rejects invalid UTC range %s → %s', (from, to) => {
    expect(reportingRange(from, to)).toBeUndefined();
  });
  it('keeps true zero, unavailable, percent and fractional centimes distinct', () => {
    expect(metricDisplay(rawMetric(0, 'centimes'))).toMatch(/0\.00/);
    expect(metricDisplay(rawMetric(null, 'centimes'))).toBe('Unavailable');
    expect(metricDisplay(report.metrics.cancellation_rate_pct)).toBe('10%');
    expect(metricDisplay(report.metrics.delivered_order_roas)).toBe('2.5×');
    expect(metricDisplay(report.metrics.cost_per_delivered_order)).toBe(
      'MAD 20.00333333 / delivered order',
    );
    expect(formatDecimal('0.000001')).toBe('0.000001');
  });
  it('retains negative estimated contribution without a profit formula', () => {
    expect(
      metricDisplay({ ...report.metrics.estimated_contribution_centimes, value: -4200 }),
    ).toMatch(/-.*42\.00/);
    expect(analyticsSchema.parse(report).metrics.estimated_contribution_centimes.status).toBe(
      'ESTIMATED',
    );
  });
  it.each(['spend', 'count', 'ratio-metadata'])('rejects an unsafe integer in %s', (where) => {
    const broken = structuredClone(report);
    if (where === 'spend') broken.spend_centimes = Number.MAX_SAFE_INTEGER + 1;
    if (where === 'count') broken.commerce.delivered = Number.MAX_SAFE_INTEGER + 1;
    if (where === 'ratio-metadata')
      broken.metrics.delivered_order_roas.numerator = Number.MAX_SAFE_INTEGER + 1;
    expect(analyticsSchema.safeParse(broken).success).toBe(false);
  });
  it('breaks chart lines at null observations and missing UTC days', () => {
    const lines = segments(daily, (row) => rawMetric(row.spend_centimes, 'centimes'));
    expect(lines.map((line) => line.map((p) => p.value))).toEqual([[0], [10000]]);
    expect(segments([daily[0]!, daily[2]!], (row) => rawMetric(row.clicks, 'clicks'))).toHaveLength(
      2,
    );
  });
  it('rejects non-MAD or wrong units instead of converting silently', () => {
    expect(analyticsSchema.safeParse({ ...report, currency: 'USD' }).success).toBe(false);
    expect(
      analyticsSchema.safeParse({
        ...report,
        metrics: {
          ...report.metrics,
          cancellation_rate_pct: { ...report.metrics.cancellation_rate_pct, unit: 'ratio' },
        },
      }).success,
    ).toBe(false);
  });
});
