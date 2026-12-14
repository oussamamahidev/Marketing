import { Link } from 'react-router-dom';
import { ArrowRight, Check } from 'lucide-react';
import { useAdAccounts } from '../meta/queries';
import { CatalogSelectors } from './Selectors';
import { Notice, PageHeader } from '../../shared/ui/components';
export function Preparation() {
  const accounts = useAdAccounts();
  const compatible = accounts.data?.some(
    (account) => account.currency === 'MAD' && account.is_active,
  );
  return (
    <>
      <PageHeader
        eyebrow="Campaign studio / Preparation"
        title="Give your idea a foundation."
        description="Start with account access, a product and an authorized creative."
      />
      <div className="preparation-layout">
        <aside className="chapter-rail" aria-label="Preparation checklist">
          <div className="chapter">
            <span>01</span>
            <div>
              <h2>Account access</h2>
              <p>
                {compatible ? 'A compatible account is available.' : 'Check an active MAD account.'}
              </p>
            </div>
          </div>
          <div className="chapter">
            <span>02</span>
            <div>
              <h2>Product & creative</h2>
              <p>Use your platform’s authorized selectors.</p>
            </div>
          </div>
          <div className="chapter">
            <span>03</span>
            <div>
              <h2>Direction & review</h2>
              <p>Proposal generation is not yet available in this interface.</p>
            </div>
          </div>
        </aside>
        <section className="surface preparation-surface">
          <div className="section-heading">
            <h2>Start with the right context.</h2>
            <Link className="text-link" to="/connections">
              Review accounts <ArrowRight size={15} />
            </Link>
          </div>
          <CatalogSelectors />
          <div className="section-gap">
            <Notice title="Preparation, without publication">
              This workspace currently supports account and catalog preparation. It does not submit
              proposals or financial actions from this screen.
            </Notice>
          </div>
        </section>
      </div>
      <p className="workflow-note">
        <Check size={15} />
        Human approval remains a separate decision.
      </p>
    </>
  );
}
