import { z } from '../api/validation-policy';
export const utcDay = z
  .string()
  .regex(/^\d{4}-\d{2}-\d{2}$/)
  .refine((value) => {
    const date = new Date(`${value}T00:00:00Z`);
    return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
  });
export interface ReportingRange {
  date_start: string;
  date_end: string;
}
export function todayUtc(now = new Date()) {
  return now.toISOString().slice(0, 10);
}
export function nextUtcDay(value: string) {
  utcDay.parse(value);
  const date = new Date(`${value}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + 1);
  return date.toISOString().slice(0, 10);
}
export function reportingRange(from: string, through: string): ReportingRange | undefined {
  if (!utcDay.safeParse(from).success || !utcDay.safeParse(through).success || from > through)
    return undefined;
  return { date_start: from, date_end: nextUtcDay(through) };
}
export function previousUtcDay(value: string) {
  utcDay.parse(value);
  const date = new Date(`${value}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() - 1);
  return date.toISOString().slice(0, 10);
}
export function utcInstant(value: string) {
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(value)) return undefined;
  const result = `${value}:00.000Z`;
  const date = new Date(result);
  return Number.isFinite(date.getTime()) && date.toISOString() === result ? result : undefined;
}
