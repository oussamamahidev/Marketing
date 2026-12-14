import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, Feather } from 'lucide-react';
import { useRuntime } from '../../app/context';
import {
  EmptyState,
  ErrorState,
  MoneyValue,
  PageHeader,
  PageSkeleton,
  StatusBadge,
} from '../../shared/ui/components';
import { formatDate, shortId } from '../../shared/ui/format';
import { useProposals } from './hooks';
export function Proposals() {
  const { identity } = useRuntime();
  const [pages, setPages] = useState<(string | undefined)[]>([undefined]);
  const query = useProposals(pages[pages.length - 1]);
  const last = query.data?.at(-1)?.draft_id;
  return (
    <>
      <PageHeader
        eyebrow="Proposal library"
        title="Ideas worth reviewing."
        description="Saved proposals from your current seller scope. Full AI review is available only in the session that received it."
        action={
          identity.has('ads.manage') && (
            <Link to="/campaigns/new" className="button button-featured">
              <Feather size={17} />
              New proposal
            </Link>
          )
        }
      />
      <section className="surface proposal-library">
        {query.isPending ? (
          <PageSkeleton />
        ) : query.isError ? (
          <ErrorState
            error={query.error}
            retry={() => {
              void query.refetch();
            }}
          />
        ) : !query.data?.length ? (
          <EmptyState title="No proposals on this page">
            Your seller scope returned no further saved proposals.
          </EmptyState>
        ) : (
          <div className="table-scroll">
            <table>
              <caption className="sr-only">Saved proposals</caption>
              <thead>
                <tr>
                  <th>Proposal</th>
                  <th>Account</th>
                  <th>Daily budget</th>
                  <th>State</th>
                  <th>Created</th>
                  <th>
                    <span className="sr-only">Review</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {query.data.map((item) => (
                  <tr key={item.draft_id}>
                    <td>
                      <strong>{shortId(item.draft_id)}</strong>
                      <small className="table-subtext">{item.goal}</small>
                    </td>
                    <td>{item.ad_account_id}</td>
                    <td>
                      <MoneyValue centimes={item.budget_centimes} />
                    </td>
                    <td>
                      <StatusBadge value={item.status} namespace="Proposal" />
                    </td>
                    <td>{formatDate(item.created_at)}</td>
                    <td>
                      <Link
                        className="text-link"
                        to={`/proposals/${item.draft_id}`}
                        aria-label={`Review proposal ${shortId(item.draft_id)}`}
                      >
                        Review <ArrowUpRight size={15} />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <nav className="pagination" aria-label="Proposal pages">
          <button
            className="button button-secondary"
            disabled={pages.length === 1 || query.isFetching}
            onClick={() => setPages((prior) => prior.slice(0, -1))}
          >
            Previous page
          </button>
          <button
            className="button button-secondary"
            disabled={!last || query.isFetching}
            onClick={() => setPages((prior) => [...prior, last])}
          >
            Next page
          </button>
        </nav>
      </section>
    </>
  );
}
