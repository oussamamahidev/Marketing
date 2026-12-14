import { formatMoney, parseBudget } from './format';
import { approvedMediaUrl } from '../../features/catalog/contracts';
it('parses centimes exactly from decimal text', () => {
  expect(parseBudget('50.01')).toBe(5001);
  expect(parseBudget('0.1')).toBe(10);
  expect(parseBudget('90071992547409.91')).toBe(Number.MAX_SAFE_INTEGER);
});
it('rejects extra precision, unsafe integers and non-decimal input', () => {
  for (const input of ['1.001', '90071992547409.92', '1e3', '-4', 'NaN'])
    expect(() => parseBudget(input)).toThrow();
});
it('formats centimes without losing the fractional part at the safe boundary', () => {
  expect(formatMoney(5001, 'en-MA')).toContain('50.01');
  expect(formatMoney(Number.MAX_SAFE_INTEGER, 'en-MA')).toContain('90,071,992,547,409.91');
  expect(formatMoney(-1, 'en-MA')).toContain('0.01');
});
it('rejects unsafe money received as a JS number', () => {
  expect(() => formatMoney(Number.MAX_SAFE_INTEGER + 1)).toThrow();
});
it('only renders media on documented credential-free HTTPS origins', () => {
  const origins = ['https://media.example'];
  expect(approvedMediaUrl('https://media.example/product.jpg', origins)).toBe(
    'https://media.example/product.jpg',
  );
  for (const url of [
    'javascript:alert(1)',
    'http://media.example/a',
    'https://user:pass@media.example/a',
    'https://media.example.evil/a',
  ])
    expect(approvedMediaUrl(url, origins)).toBeUndefined();
});

it('keeps both integer and fractional currency digits in the selected locale', () => {
  expect(formatMoney(5001, 'ar-EG')).toContain('٥٠٫٠١');
});
