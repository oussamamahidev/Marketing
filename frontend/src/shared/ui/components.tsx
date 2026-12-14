import { metricDisplay } from './metrics';
import * as Dialog from '@radix-ui/react-dialog';
import { AlertCircle, ArrowRight, Ban, Check, Info, LoaderCircle, X } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useRef, type ReactNode } from 'react';
import { ApiError } from '../api/errors';
import type { Metric } from '../api/schemas';
import { formatMoney } from './format';
import { useDisplayLocale } from '../../app/context';

export function PageHeader({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <header className="page-heading">
      <div>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1>{title}</h1>
        {description && <p className="page-description">{description}</p>}
      </div>
      {action && <div className="page-heading-action">{action}</div>}
    </header>
  );
}
export function EmptyState({
  title,
  children,
  action,
  icon = <Info size={24} />,
}: {
  title: string;
  children: ReactNode;
  action?: ReactNode;
  icon?: ReactNode;
}) {
  return (
    <div className="empty-state">
      <span className="empty-icon" aria-hidden="true">
        {icon}
      </span>
      <div>
        <h3>{title}</h3>
        <div className="muted">{children}</div>
        {action && <div className="empty-action">{action}</div>}
      </div>
    </div>
  );
}
export function PermissionDenied() {
  return (
    <section className="surface">
      <EmptyState
        icon={<Ban />}
        title="This space is restricted"
        action={
          <Link className="text-link" to="/dashboard">
            Back to overview <ArrowRight size={15} />
          </Link>
        }
      >
        Your current role does not grant access. Ask your platform administrator if your
        responsibilities have changed.
      </EmptyState>
    </section>
  );
}
export function ErrorState({ error, retry }: { error: unknown; retry?: () => void }) {
  const apiError = error instanceof ApiError ? error : undefined;
  return (
    <div className="notice notice-error" role="alert">
      <AlertCircle size={20} aria-hidden="true" />
      <div>
        <h3>
          {apiError?.status === 403 ? 'Access is restricted' : 'We couldn’t load this information'}
        </h3>
        <p>
          {apiError?.message ??
            'Please refresh this view. Contact your platform administrator if it remains unavailable.'}
        </p>
        {apiError?.requestId && (
          <p className="support-id">Support reference: {apiError.requestId}</p>
        )}
        {retry && apiError?.status !== 403 && apiError?.status !== 401 && (
          <button className="text-button" type="button" onClick={retry}>
            Try a refresh
          </button>
        )}
      </div>
    </div>
  );
}
export function Notice({
  title,
  children,
  kind = 'info',
}: {
  title: string;
  children: ReactNode;
  kind?: 'info' | 'warning' | 'success';
}) {
  return (
    <div className={`notice notice-${kind}`}>
      <span aria-hidden="true">
        {kind === 'success' ? <Check size={20} /> : <Info size={20} />}
      </span>
      <div>
        <h3>{title}</h3>
        <div>{children}</div>
      </div>
    </div>
  );
}
export function PageSkeleton({ label = 'Loading workspace information' }: { label?: string }) {
  return (
    <div className="loading-surface" role="status">
      <LoaderCircle className="loading-spinner" size={20} aria-hidden="true" />
      <span>{label}</span>
      <div className="skeleton-lines" aria-hidden="true">
        <i />
        <i />
        <i />
      </div>
    </div>
  );
}
const positive = new Set(['CONNECTED', 'ACTIVE', 'APPROVED', 'AVAILABLE']);
const attention = new Set([
  'PENDING',
  'PENDING_APPROVAL',
  'EXECUTING',
  'PUBLISHING',
  'RECONCILIATION_REQUIRED',
  'ESTIMATED',
  'EXPIRED',
]);
const negative = new Set(['FAILED', 'ERROR', 'REVOKED', 'REJECTED']);
export function StatusBadge({ value, namespace }: { value: string; namespace: string }) {
  const tone = positive.has(value)
    ? 'positive'
    : attention.has(value)
      ? 'attention'
      : negative.has(value)
        ? 'negative'
        : 'neutral';
  return (
    <span
      className={`status-badge status-${tone}`}
      aria-label={`${namespace}: ${value.replaceAll('_', ' ').toLowerCase()}`}
    >
      <span aria-hidden="true" className="status-dot" />
      {value.replaceAll('_', ' ').toLowerCase()}
    </span>
  );
}
export function MoneyValue({ centimes, locale }: { centimes: number; locale?: string }) {
  const platformLocale = useDisplayLocale();
  return <span className="money-value">{formatMoney(centimes, locale ?? platformLocale)}</span>;
}
export function MetricValue({ metric, locale }: { metric: Metric; locale?: string }) {
  const platformLocale = useDisplayLocale();
  const unavailable = metric.status === 'UNAVAILABLE' || metric.value === null;
  return (
    <span className={unavailable ? 'metric-unavailable' : 'metric-value'}>
      <span>{metricDisplay(metric, locale ?? platformLocale)}</span>
      {metric.status === 'ESTIMATED' && (
        <StatusBadge value="ESTIMATED" namespace="Metric availability" />
      )}
      {metric.reason && <small>{metric.reason.replaceAll('_', ' ').toLowerCase()}</small>}
      {!unavailable && metric.numerator != null && metric.denominator != null && (
        <details className="exact-ratio">
          <summary>Exact ratio</summary>
          <span>
            {metric.numerator} / {metric.denominator} {metric.unit}
          </span>
        </details>
      )}
    </span>
  );
}
export function ConfirmDialog({
  open,
  onOpenChange,
  title,
  description,
  children,
  footer,
}: {
  open: boolean;
  onOpenChange(open: boolean): void;
  title: string;
  description: string;
  children?: ReactNode;
  footer?: ReactNode;
}) {
  const returnFocus = useRef<HTMLElement | null>(null);
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="dialog-overlay" />
        <Dialog.Content
          className="dialog-content"
          onOpenAutoFocus={() => {
            returnFocus.current =
              document.activeElement instanceof HTMLElement ? document.activeElement : null;
          }}
          onCloseAutoFocus={(event) => {
            event.preventDefault();
            const target = returnFocus.current?.isConnected
              ? returnFocus.current
              : document.getElementById('main-content');
            target?.focus();
          }}
        >
          <Dialog.Title>{title}</Dialog.Title>
          <Dialog.Description>{description}</Dialog.Description>
          {children && <div className="dialog-body">{children}</div>}
          {footer && <div className="dialog-footer">{footer}</div>}
          <Dialog.Close className="icon-button dialog-close" aria-label="Close dialog">
            <X size={19} />
          </Dialog.Close>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function Field({
  label,
  id,
  children,
  help,
  error,
}: {
  label: string;
  id: string;
  children: ReactNode;
  help?: string;
  error?: string;
}) {
  return (
    <div className="form-field">
      <label htmlFor={id}>{label}</label>
      {children}
      {help && (
        <p id={`${id}-help`} className="muted">
          {help}
        </p>
      )}
      {error && (
        <p id={`${id}-error`} className="field-error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
export function Pagination({
  hasNext,
  hasPrevious,
  pending,
  onNext,
  onPrevious,
}: {
  hasNext: boolean;
  hasPrevious: boolean;
  pending: boolean;
  onNext(): void;
  onPrevious(): void;
}) {
  return (
    <nav className="pagination" aria-label="Campaign pages">
      <button
        className="button button-secondary"
        disabled={!hasPrevious || pending}
        onClick={onPrevious}
      >
        Previous page
      </button>
      <button className="button button-secondary" disabled={!hasNext || pending} onClick={onNext}>
        Next page <ArrowRight size={16} />
      </button>
    </nav>
  );
}
export function Toast({ message, onDismiss }: { message: string; onDismiss(): void }) {
  return (
    <div className="toast" role="status">
      <Check size={18} aria-hidden="true" />
      <span>{message}</span>
      <button className="icon-button" aria-label="Dismiss message" onClick={onDismiss}>
        <X size={16} />
      </button>
    </div>
  );
}
