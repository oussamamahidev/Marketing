import { Link, useParams, useNavigate } from 'react-router-dom';
import { useAnalytics, useSummary, useDaily } from './queries';
import { useCampaign, useCampaigns } from '../campaigns/queries';
import { ReportingPeriod, useReportingPeriod } from '../../shared/ui/ReportingPeriod';
import { CursorControls, useCursor } from '../../shared/ui/CursorControls';
import { utcDay } from '../../shared/ui/dates';
import { uuid } from '../../shared/api/schemas';
import {
  EmptyState,
  ErrorState,
  Field,
  MetricValue,
  Notice,
  PageHeader,
  PageSkeleton,
} from '../../shared/ui/components';
import { shortId } from '../../shared/ui/format';
import { AnalyticsSummary, rawMetric } from './Summary';
import { DailyTrends } from './Trends';
export function AnalyticsIndex() {
  const period = useReportingPeriod(),
    navigation = useCursor(),
    navigate = useNavigate();
  const validCursor = !navigation.cursor || uuid.safeParse(navigation.cursor).success;
  const query = useAnalytics(validCursor ? period.range : undefined, navigation.cursor),
    campaigns = useCampaigns();
  return (
    <>
      <PageHeader
        eyebrow="Campaign reporting / MAD"
        title="Evidence, in perspective."
        description="Campaign rows for an explicit UTC period. No seller-wide financial aggregate is available."
      />
      <ReportingPeriod period={period} />
      <div className="surface campaign-picker">
        <Field label="Choose a shown authorized campaign" id="analytics-campaign">
          <select
            id="analytics-campaign"
            value=""
            disabled={!campaigns.data}
            onChange={(e) => {
              if (e.target.value)
                void navigate(
                  `/analytics/${e.target.value}?from=${period.from}&through=${period.through}`,
                );
            }}
          >
            <option value="">Choose a campaign</option>
            {campaigns.data?.items.map((c) => (
              <option key={c.campaign_id} value={c.campaign_id}>
                Campaign {shortId(c.campaign_id)} · {c.ad_account_id}
              </option>
            ))}
          </select>
        </Field>
        <Link className="text-link" to="/campaigns">
          Browse authorized campaign pages →
        </Link>
        <p className="fine-print">
          These choices come from one campaign page. Collection reporting accepts dates and cursor
          only.
        </p>
      </div>
      {!validCursor && (
        <Notice title="Invalid report cursor">
          Use a UUID collection cursor or return to the first page.
          <button className="text-link" onClick={navigation.first}>
            First report page
          </button>
        </Notice>
      )}
      {period.range && validCursor && (
        <section className="surface report-index">
          <div className="section-heading">
            <h2>Campaigns in this report page</h2>
            <span className="muted">
              {query.data?.items.length ?? '…'} shown · no aggregate totals
            </span>
          </div>
          {query.isPending ? (
            <PageSkeleton label="Loading period campaign reports" />
          ) : query.isError ? (
            <ErrorState
              error={query.error}
              retry={() => {
                void query.refetch();
              }}
            />
          ) : !query.data.items.length ? (
            <EmptyState title="No campaign reports in this page">
              No financial totals are inferred from an empty collection.
            </EmptyState>
          ) : (
            <div className="table-scroll" tabIndex={0} aria-label="Campaign analytics table">
              <table>
                <caption>Current campaign report page · UTC · values are per campaign</caption>
                <thead>
                  <tr>
                    <th>Campaign</th>
                    <th>Spend · MAD</th>
                    <th>Delivered-order ROAS</th>
                    <th>Estimated contribution</th>
                    <th>Period</th>
                  </tr>
                </thead>
                <tbody>
                  {query.data.items.map((r) => (
                    <tr key={r.campaign_id}>
                      <th scope="row">
                        <Link
                          to={`/analytics/${r.campaign_id}?from=${period.from}&through=${period.through}`}
                          className="table-link"
                        >
                          Campaign {shortId(r.campaign_id)}
                        </Link>
                      </th>
                      <td>
                        <MetricValue metric={rawMetric(r.spend_centimes, 'centimes')} />
                      </td>
                      <td>
                        <MetricValue metric={r.metrics.delivered_order_roas} />
                      </td>
                      <td>
                        <MetricValue metric={r.metrics.estimated_contribution_centimes} />
                      </td>
                      <td>
                        {r.provisional ? 'Provisional' : 'Observed'}
                        {!r.period_alignment_available ? ' · alignment unavailable' : ''}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <CursorControls
            navigation={navigation}
            next={query.data?.next_cursor}
            pending={query.isFetching}
            label="Analytics collection"
          />
        </section>
      )}
    </>
  );
}
export function AnalyticsDetail() {
  const { campaignId } = useParams(),
    period = useReportingPeriod(),
    navigation = useCursor('day_cursor');
  const campaign = useCampaign(campaignId);
  const cursorValid =
    !navigation.cursor ||
    (utcDay.safeParse(navigation.cursor).success &&
      !!period.range &&
      navigation.cursor >= period.range.date_start &&
      navigation.cursor < period.range.date_end);
  const summary = useSummary(campaignId, period.range),
    daily = useDaily(campaignId, period.range, navigation.cursor, cursorValid);
  if (!uuid.safeParse(campaignId).success)
    return (
      <Notice title="Invalid campaign reference">
        Choose an authorized campaign from campaign reads.
      </Notice>
    );
  return (
    <>
      <PageHeader
        eyebrow="Campaign report / MAD"
        title={`Campaign ${shortId(campaignId!)}, by the evidence.`}
        description="Delivered outcomes, provider information and estimates retain their separate meaning."
        action={
          <Link className="button button-secondary" to={`/campaigns/${campaignId}`}>
            Campaign operations
          </Link>
        }
      />
      <ReportingPeriod period={period} />
      {campaign.data && (
        <p className="report-reference">
          Account {campaign.data.ad_account_id} · product {campaign.data.product_id} · local{' '}
          {campaign.data.status}; external {campaign.data.external_status ?? 'not reported'}
        </p>
      )}
      {period.range &&
        (summary.isPending ? (
          <PageSkeleton label="Loading campaign summary" />
        ) : summary.isError ? (
          <ErrorState
            error={summary.error}
            retry={() => {
              void summary.refetch();
            }}
          />
        ) : (
          summary.data && <AnalyticsSummary row={summary.data} />
        ))}
      {!cursorValid && (
        <Notice title="Invalid daily date cursor">
          The daily cursor is a UTC date within this reporting range, not a UUID.
          <button className="text-link" onClick={navigation.first}>
            First daily page
          </button>
        </Notice>
      )}
      {period.range && cursorValid && (
        <div className="section-gap">
          {daily.isPending ? (
            <PageSkeleton label="Loading daily reporting observations" />
          ) : daily.isError ? (
            <ErrorState
              error={daily.error}
              retry={() => {
                void daily.refetch();
              }}
            />
          ) : daily.data.items.length ? (
            <DailyTrends rows={daily.data.items} />
          ) : (
            <EmptyState title="No daily periods in this page">
              No trend is invented for missing observations.
            </EmptyState>
          )}
          <CursorControls
            navigation={navigation}
            next={daily.data?.next_cursor}
            pending={daily.isFetching}
            label="Daily date"
          />
        </div>
      )}
    </>
  );
}
