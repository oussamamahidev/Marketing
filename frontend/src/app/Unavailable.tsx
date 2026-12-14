import { ArrowRight, Compass } from 'lucide-react';
import { Link } from 'react-router-dom';
import { EmptyState, Notice, PageHeader } from '../shared/ui/components';
export function Unavailable({ title, description }: { title: string; description: string }) {
  return (
    <>
      <PageHeader eyebrow="Workspace" title={title} description={description} />
      <section className="surface">
        <EmptyState
          title="This view is not available yet"
          icon={<Compass size={25} />}
          action={
            <Link className="text-link" to="/dashboard">
              Back to overview <ArrowRight size={15} />
            </Link>
          }
        >
          Connection management and current campaign records are available in this workspace. This
          feature needs its dedicated interface and integration verification.
        </EmptyState>
      </section>
    </>
  );
}
export function AdminPlaceholder() {
  return (
    <>
      <PageHeader
        eyebrow="Platform administration"
        title="Changes with real impact."
        description="Platform administrator identity and explicit permissions are required."
      />
      <Notice kind="warning" title="Global control is not enabled in this interface">
        No write-control changes are submitted from this page. The dedicated confirmation and
        versioned control interface is required before enabling it.
      </Notice>
    </>
  );
}
