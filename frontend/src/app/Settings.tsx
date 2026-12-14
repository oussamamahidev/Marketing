import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link } from 'react-router-dom';
import { ArrowRight, LockKeyhole, Palette, Plug } from 'lucide-react';
import { useIdentity, useRuntime } from './context';
import { usePreferences, savePreferences, type Preferences } from './preferences';
import { Field, Notice, PageHeader, Toast } from '../shared/ui/components';
export function Settings() {
  const preferences = usePreferences();
  const snapshot = useIdentity();
  const { identity, api } = useRuntime();
  const [saved, setSaved] = useState(false);
  const { register, handleSubmit } = useForm<Preferences>({ defaultValues: preferences });
  return (
    <>
      <PageHeader
        eyebrow="Make yourself at home"
        title="Your workspace, thoughtfully set."
        description="Display preferences stay on this device. Platform access follows your existing identity."
      />
      <div className="settings-grid">
        <section className="surface settings-surface">
          <div className="section-heading">
            <h2>
              <Palette size={21} />
              Display preferences
            </h2>
          </div>
          <form
            onSubmit={handleSubmit((values) => {
              savePreferences(values);
              setSaved(true);
            })}
          >
            <Field
              label="Number and currency format"
              id="number-locale"
              help="Interface copy remains English. Financial amounts remain MAD."
            >
              <select
                id="number-locale"
                aria-describedby="number-locale-help"
                {...register('numberLocale')}
              >
                <option value="platform">Platform number format</option>
                <option value="en-MA">English number format</option>
                <option value="fr-MA">French number format</option>
              </select>
            </Field>
            <Field label="Table spacing" id="density">
              <select id="density" {...register('density')}>
                <option value="comfortable">Comfortable</option>
                <option value="compact">Compact</option>
              </select>
            </Field>
            <button className="button button-primary" type="submit">
              Save display preferences
            </button>
          </form>
          <p className="fine-print">
            Only display preferences are stored locally. Identity, advertising credentials and
            campaign payloads are not stored here.
          </p>
        </section>
        <section className="surface settings-surface">
          <div className="section-heading">
            <h2>
              <LockKeyhole size={21} />
              Platform identity
            </h2>
          </div>
          <dl className="fact-list">
            <div>
              <dt>Session</dt>
              <dd>
                {snapshot.phase === 'setup'
                  ? 'Platform integration required'
                  : snapshot.phase === 'authenticated'
                    ? 'Available'
                    : 'Sign-in required'}
              </dd>
            </div>
            <div>
              <dt>Seller</dt>
              <dd>
                {snapshot.session?.sellerName ?? snapshot.session?.sellerId ?? 'Not available'}
              </dd>
            </div>
            <div>
              <dt>Account</dt>
              <dd>{snapshot.session?.displayName ?? 'Not available'}</dd>
            </div>
            <div>
              <dt>API origin</dt>
              <dd>{api.origin}</dd>
            </div>
          </dl>
          <Link className="text-link" to="/connections">
            Review connections <ArrowRight size={16} />
          </Link>
          {identity.host?.refresh && (
            <button
              className="text-button"
              onClick={() => {
                void identity.runHostAction(async () => {
                  await identity.host?.refresh?.();
                });
              }}
            >
              Refresh platform session
            </button>
          )}
        </section>
      </div>
      <section id="support" className="section-gap" tabIndex={-1}>
        <Notice title="A connected workspace starts with your platform">
          <p>
            Your platform administrator supplies the existing sign-in integration, browser API
            access and authorized product/creative selectors. You never need to paste an advertising
            token or create another password here.
          </p>
          <p>
            <Plug size={15} aria-hidden="true" />
            Connection/account reads require configured backend dependencies and your current
            permissions.
          </p>
        </Notice>
      </section>
      {saved && (
        <Toast
          message="Display preferences saved on this device."
          onDismiss={() => setSaved(false)}
        />
      )}
    </>
  );
}
