import { useSearchParams } from 'react-router-dom';
import { CampaignFilters, readCampaignFilters } from './Filters';
import { CursorControls, useCursor } from '../../shared/ui/CursorControls';
import { CampaignControls } from './Controls';
import { Recommendations } from '../recommendations/Recommendations';
import { ArrowRight } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { useCampaigns, useCampaign } from './queries';
import { CampaignTable } from './CampaignTable';
import { useDisplayLocale, useRuntime } from '../../app/context';
import {
  ErrorState,
  Notice,
  PageHeader,
  PageSkeleton,
  StatusBadge,
} from '../../shared/ui/components';
import { formatDate, shortId } from '../../shared/ui/format';
import { uuid } from '../../shared/api/schemas';
export function Campaigns() {
  const [params] = useSearchParams();
  const navigation = useCursor();
  const parsed = readCampaignFilters(params);
  const valid = parsed.success && (!navigation.cursor || uuid.safeParse(navigation.cursor).success);
  const records = useCampaigns(navigation.cursor, parsed.success ? parsed.data : {}, valid);
  const { identity } = useRuntime();
  return (
    <>
      <PageHeader
        eyebrow="Ideas in motion"
        title="Campaigns, in context."
        description="Read the current business state of your seller’s campaign records."
        action={
          identity.has('ads.manage') ? (
            <Link className="button button-primary" to="/campaigns/new">
              Prepare a campaign <ArrowRight size={16} />
            </Link>
          ) : undefined
        }
      />
      <CampaignFilters />
      {!valid && (
        <Notice title="Invalid campaign filters" kind="warning">
          Choose valid references and ordered timezone-aware creation instants. No list request is
          sent.
        </Notice>
      )}
      <section className="surface">
        <div className="section-heading">
          <h2>Your campaign records</h2>
          {records.data && (
            <span className="muted">{records.data.items.length} shown in this page</span>
          )}
        </div>
        {!valid ? (
          <p>Clear the invalid filters to resume campaign reads.</p>
        ) : records.isPending ? (
          <PageSkeleton />
        ) : records.isError ? (
          <ErrorState
            error={records.error}
            retry={() => {
              void records.refetch();
            }}
          />
        ) : (
          <CampaignTable items={records.data?.items ?? []} />
        )}
        <CursorControls
          navigation={navigation}
          next={records.data?.next_cursor}
          pending={records.isFetching}
          label="Campaign"
        />
      </section>
    </>
  );
}
export function CampaignDetail() {
  const locale = useDisplayLocale();
  const { campaignId } = useParams();
  const result = useCampaign(campaignId);
  if (!uuid.safeParse(campaignId).success)
    return (
      <Notice title="Invalid campaign reference" kind="warning">
        Return to the campaign list and select an authorized record.
      </Notice>
    );
  if (result.isPending) return <PageSkeleton />;
  if (result.isError)
    return (
      <ErrorState
        error={result.error}
        retry={() => {
          void result.refetch();
        }}
      />
    );
  const campaign = result.data;
  if (!campaign) return null;
  return (
    <>
      <PageHeader
        eyebrow="Campaign record"
        title={`Campaign ${shortId(campaign.campaign_id)}`}
        description="Local and external status are separate observations."
        action={
          <Link className="button button-secondary" to="/campaigns">
            Back to campaigns
          </Link>
        }
      />
      <section className="surface detail-surface">
        <div className="section-heading">
          <h2>Current state</h2>
          <StatusBadge value={campaign.status} namespace="Campaign business state" />
        </div>
        <dl className="fact-list">
          <div>
            <dt>Ad account</dt>
            <dd>{campaign.ad_account_id}</dd>
          </div>
          <div>
            <dt>Product reference</dt>
            <dd>{campaign.product_id}</dd>
          </div>
          <div>
            <dt>External status</dt>
            <dd>{campaign.external_status ?? 'Not reported'}</dd>
          </div>
          <div>
            <dt>External campaign reference</dt>
            <dd>{campaign.external_campaign_id ?? 'Not reported'}</dd>
          </div>
          <div>
            <dt>Created · UTC</dt>
            <dd>{formatDate(campaign.created_at, locale)}</dd>
          </div>
          <div>
            <dt>Last record update · UTC</dt>
            <dd>{formatDate(campaign.updated_at, locale)}</dd>
          </div>
        </dl>
        {campaign.upstream_state_warning && (
          <Notice kind="warning" title="External outcome is uncertain">
            The provider state is not confirmed. Check authoritative status before another action.
          </Notice>
        )}
        {campaign.failure_code && (
          <Notice kind="warning" title="A failure was reported">
            {campaign.failure_code}
          </Notice>
        )}
      </section>
      <p className="fine-print">
        Last record update is not the last provider sync. Reporting exposes separate performance and
        commerce observation times.
      </p>
      <Link
        className="button button-featured section-gap"
        to={`/analytics/${campaign.campaign_id}`}
      >
        Open campaign report →
      </Link>
      <CampaignControls campaign={campaign} refresh={() => result.refetch()} />
      <Recommendations campaignId={campaign.campaign_id} />
    </>
  );
}
