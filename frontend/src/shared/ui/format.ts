export function parseBudget(value: string): number {
  const match = /^(\d+)(?:\.(\d{1,2}))?$/.exec(value.trim());
  if (!match || !match[1]) throw new Error('Enter an amount with at most two decimal places.');
  const centimes = BigInt(match[1]) * 100n + BigInt((match[2] ?? '').padEnd(2, '0') || '0');
  if (centimes > BigInt(Number.MAX_SAFE_INTEGER))
    throw new Error('This amount cannot be represented safely.');
  return Number(centimes);
}
export function formatMoney(centimes: number, locale = 'en-MA') {
  if (!Number.isSafeInteger(centimes)) throw new Error('Money requires safe integer centimes.');
  const absolute = BigInt(centimes < 0 ? -centimes : centimes);
  const integer = new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(
    absolute / 100n,
  );
  const fraction = new Intl.NumberFormat(locale, {
    useGrouping: false,
    minimumIntegerDigits: 2,
    maximumFractionDigits: 0,
  }).format(absolute % 100n);
  return new Intl.NumberFormat(locale, {
    style: 'currency',
    currency: 'MAD',
    currencyDisplay: 'code',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
    .formatToParts(centimes < 0 ? -1 : 0)
    .map((part) =>
      part.type === 'integer' ? integer : part.type === 'fraction' ? fraction : part.value,
    )
    .join('');
}
export function formatDate(value: string, locale = 'en-MA') {
  return new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeZone: 'UTC' }).format(
    new Date(value),
  );
}
export function shortId(value: string) {
  return value.slice(0, 8);
}
