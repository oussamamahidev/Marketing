import { z } from '../../shared/api/validation-policy';
export const productSchema = z.object({
  productId: z.string().uuid(),
  title: z.string().min(1),
  availableUnits: z.number().int().nonnegative().safe().nullable(),
  grossMarginPct: z.string().nullable(),
  thumbnailUrl: z.string().nullable(),
});
export const creativeSchema = z.object({
  creativeId: z.string().uuid(),
  productId: z.string().uuid(),
  title: z.string().min(1),
  mediaUrl: z.string().nullable(),
  status: z.string(),
});
export type ProductSummary = z.infer<typeof productSchema>;
export type CreativeSummary = z.infer<typeof creativeSchema>;
export interface CatalogSelectors {
  approvedMediaOrigins: readonly string[];
  listProducts(options: { signal: AbortSignal }): Promise<ProductSummary[]>;
  listCreatives(options: { productId: string; signal: AbortSignal }): Promise<CreativeSummary[]>;
}
export function approvedMediaUrl(raw: string | null, origins: readonly string[]) {
  if (!raw) return undefined;
  try {
    const url = new URL(raw);
    return url.protocol === 'https:' &&
      !url.username &&
      !url.password &&
      origins.includes(url.origin)
      ? url.href
      : undefined;
  } catch {
    return undefined;
  }
}
