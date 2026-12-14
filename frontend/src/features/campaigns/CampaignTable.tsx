import { Link } from 'react-router-dom';
import { Megaphone } from 'lucide-react';
import type { Campaign } from '../../shared/api/schemas';
import { EmptyState, StatusBadge } from '../../shared/ui/components';
import { formatDate, shortId } from '../../shared/ui/format';
import { useDisplayLocale } from '../../app/context';
export function CampaignTable({ items }: { items: Campaign[] }) {
  const locale = useDisplayLocale();
  if (items.length === 0)
    return (
      <EmptyState icon={<Megaphone />} title="No campaigns in this view">
        Your authorized campaign records will appear here when they are available.
      </EmptyState>
    );
  return (
    <div
      className="table-scroll"
      tabIndex={0}
      aria-label="Campaign table, scroll horizontally if needed"
    >
      <table>
        <caption className="sr-only">Campaigns in the current page</caption>
        <thead>
          <tr>
            <th scope="col">Campaign</th>
            <th scope="col">Ad account</th>
            <th scope="col">Local status</th>
            <th scope="col">External / warning</th>
            <th scope="col">Created · UTC</th>
            <th scope="col">Updated · UTC</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.campaign_id}>
              <td>
                <Link className="table-link" to={`/campaigns/${item.campaign_id}`}>
                  Campaign {shortId(item.campaign_id)} <span aria-hidden="true">↗</span>
                </Link>
                <small>Product {shortId(item.product_id)}</small>
              </td>
              <td>{item.ad_account_id}</td>
              <td>
                <StatusBadge value={item.status} namespace="Campaign business state" />
              </td>
              <td>
                {item.external_status ?? 'Not reported'}
                {item.upstream_state_warning && (
                  <small>External outcome uncertain · local reconciliation required</small>
                )}
                {item.failure_code && <small>Failure: {item.failure_code}</small>}
              </td>
              <td>{formatDate(item.created_at, locale)}</td>
              <td>{formatDate(item.updated_at, locale)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
