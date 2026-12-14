import type { Metric } from '../api/schemas';
import { formatMoney } from './format';
// Decimal presentation uses string/BigInt operations, never financial float arithmetic.
export function formatDecimal(value: string | number, locale = 'en-MA', shift = 0) {
  const text = String(value);
  const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(text);
  if (!match) return text;
  const scale = (match[3]?.length ?? 0) + shift;
  const digits = `${match[2]}${match[3] ?? ''}`.padStart(scale + 1, '0');
  const whole = digits.slice(0, digits.length - scale) || '0';
  const fraction = scale ? digits.slice(-scale).replace(/0+$/, '') : '';
  const decimal =
    new Intl.NumberFormat(locale).formatToParts(1.1).find((p) => p.type === 'decimal')?.value ??
    '.';
  const numeral = new Intl.NumberFormat(locale, { useGrouping: false, maximumFractionDigits: 0 });
  const localizedFraction = [...fraction].map((digit) => numeral.format(Number(digit))).join('');
  const minus = match[1] && BigInt(digits) !== 0n ? '-' : '';
  return `${minus}${new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(BigInt(whole))}${fraction ? decimal + localizedFraction : ''}`;
}
export function metricDisplay(metric: Metric, locale = 'en-MA') {
  if (metric.status === 'UNAVAILABLE' || metric.value === null) return 'Unavailable';
  if (metric.unit === 'centimes' && typeof metric.value === 'number')
    return formatMoney(metric.value, locale);
  if (metric.unit === 'centimes' || metric.unit === 'centimes_per_order')
    return `MAD ${formatDecimal(metric.value, locale, 2)}${metric.unit === 'centimes_per_order' ? ' / delivered order' : ''}`;
  const value = formatDecimal(metric.value, locale);
  if (metric.unit === 'percent') return `${value}%`;
  if (metric.unit === 'ratio') return `${value}×`;
  return `${value} ${metric.unit}`;
}
