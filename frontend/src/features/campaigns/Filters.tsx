import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'react-router-dom';
import { z } from '../../shared/api/validation-policy';
import { useRuntime, useScope } from '../../app/context';
import { useAdAccounts } from '../meta/queries';
import { productSchema } from '../catalog/contracts';
import { campaignStatus } from '../../shared/api/schemas';
import { Field } from '../../shared/ui/components';
import { utcInstant } from '../../shared/ui/dates';
import { campaignFiltersSchema } from './contracts';
export function readCampaignFilters(params: URLSearchParams) {
  const values = Object.fromEntries(
    ['status', 'product_id', 'ad_account_id', 'created_from', 'created_to']
      .filter((key) => params.get(key))
      .map((key) => [key, params.get(key)]),
  );
  return campaignFiltersSchema.safeParse(values);
}
export function CampaignFilters() {
  const [params, setParams] = useSearchParams();
  const { identity } = useRuntime();
  const scope = useScope();
  const accounts = useAdAccounts();
  const catalog = identity.host?.catalog;
  const products = useQuery({
    queryKey: [...scope, 'catalog', 'products'],
    enabled: !!catalog && identity.has('ads.read'),
    retry: false,
    queryFn: async ({ signal }) =>
      z.array(productSchema).parse(await catalog!.listProducts({ signal })),
  });
  function change(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    next.delete('cursor');
    setParams(next);
  }
  function instant(key: string) {
    const value = params.get(key);
    if (!value) return '';
    const parsed = Date.parse(value);
    return Number.isFinite(parsed) ? new Date(parsed).toISOString().slice(0, 16) : '';
  }
  return (
    <section className="surface campaign-filters" aria-label="Campaign filters">
      <div className="filter-grid">
        <Field id="filter-status" label="Business status">
          <select
            id="filter-status"
            value={params.get('status') ?? ''}
            onChange={(e) => change('status', e.target.value)}
          >
            <option value="">All statuses</option>
            {campaignStatus.options.map((status) => (
              <option key={status} value={status}>
                {status.replaceAll('_', ' ')}
              </option>
            ))}
          </select>
        </Field>
        <Field id="filter-account" label="Advertising account">
          <select
            id="filter-account"
            disabled={!accounts.data}
            value={params.get('ad_account_id') ?? ''}
            onChange={(e) => change('ad_account_id', e.target.value)}
          >
            <option value="">All accounts</option>
            {params.get('ad_account_id') &&
              !accounts.data?.some(
                (a) => a.external_account_id === params.get('ad_account_id'),
              ) && (
                <option value={params.get('ad_account_id')!}>
                  Saved account reference · verify access
                </option>
              )}
            {accounts.data?.map((a) => (
              <option value={a.external_account_id} key={a.external_account_id}>
                {a.name} · {a.external_account_id}
              </option>
            ))}
          </select>
        </Field>
        <Field id="filter-product" label="Authorized product">
          <select
            id="filter-product"
            disabled={!products.data}
            value={params.get('product_id') ?? ''}
            onChange={(e) => change('product_id', e.target.value)}
          >
            <option value="">All products</option>
            {params.get('product_id') &&
              !products.data?.some((p) => p.productId === params.get('product_id')) && (
                <option value={params.get('product_id')!}>
                  Saved product reference · verify access
                </option>
              )}
            {products.data?.map((p) => (
              <option value={p.productId} key={p.productId}>
                {p.title}
              </option>
            ))}
          </select>
        </Field>
        <Field id="filter-created-from" label="Created from instant (UTC, inclusive)">
          <input
            id="filter-created-from"
            type="datetime-local"
            value={instant('created_from')}
            onChange={(e) => change('created_from', utcInstant(e.target.value) ?? '')}
          />
        </Field>
        <Field id="filter-created-to" label="Created through instant (UTC, inclusive)">
          <input
            id="filter-created-to"
            type="datetime-local"
            value={instant('created_to')}
            onChange={(e) => change('created_to', utcInstant(e.target.value) ?? '')}
          />
        </Field>
      </div>
      <div className="section-heading">
        <p className="fine-print">
          Server filters apply across cursor pages. Creation filters include their stated UTC
          instants; reporting uses separate UTC date periods.
        </p>
        <button className="text-link" onClick={() => setParams(new URLSearchParams())}>
          Clear filters
        </button>
      </div>
      {(!catalog || products.isError || accounts.isError) && (
        <p className="muted">
          Some authorized filter choices are unavailable. Unfiltered campaign reads remain
          available.
        </p>
      )}
    </section>
  );
}
