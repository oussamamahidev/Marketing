import {
  Activity,
  Feather,
  ArrowUpRight,
  ChevronDown,
  LayoutGrid,
  LifeBuoy,
  Megaphone,
  Menu,
  MessageSquare,
  Settings2,
  ShieldCheck,
  Unplug,
  X,
} from 'lucide-react';
import { NavLink, Outlet, Link, useLocation } from 'react-router-dom';
import { Suspense, useEffect, useState, type ReactNode } from 'react';
import { useIdentity, useRuntime } from './context';
import { NotificationBell } from '../features/notifications/NotificationBell';
import { BrandMark } from '../shared/ui/brand';
import { ConfirmDialog, PageSkeleton } from '../shared/ui/components';
import { NetworkNotice } from '../shared/ui/NetworkNotice';
import { usePreferences } from './preferences';
const items = [
  { to: '/dashboard', label: 'Overview', icon: LayoutGrid },
  { to: '/campaigns', label: 'Campaigns', icon: Megaphone },
  { to: '/proposals', label: 'Proposals', icon: Feather },
  { to: '/analytics', label: 'Analytics', icon: Activity },
  { to: '/assistant', label: 'Assistant', icon: MessageSquare },
  { to: '/connections', label: 'Connections', icon: Unplug },
];
function Rail({ onNavigate }: { onNavigate?: () => void }) {
  const { identity } = useRuntime();
  const snapshot = useIdentity();
  return (
    <>
      <Link
        to="/dashboard"
        onClick={onNavigate}
        className="brand"
        aria-label="Maroc Affiliate overview"
      >
        <BrandMark />
        <span>
          Maroc
          <br />
          Affiliate
        </span>
      </Link>
      <p className="nav-label">Seller workspace</p>
      <nav className="primary-nav" aria-label="Workspace">
        {items
          .filter(
            (item) =>
              snapshot.phase !== 'authenticated' ||
              identity.has('ads.read') ||
              item.to === '/dashboard',
          )
          .map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={onNavigate}
              className={({ isActive }) => `nav-item ${isActive ? 'is-active' : ''}`}
            >
              <item.icon size={19} />
              <span>{item.label}</span>
            </NavLink>
          ))}
        {snapshot.session?.isPlatformAdmin && identity.has('ads.admin') && (
          <NavLink to="/admin" className="nav-item" onClick={onNavigate}>
            <ShieldCheck size={19} />
            <span>Admin controls</span>
          </NavLink>
        )}
      </nav>
      <div className="rail-tools">
        <NavLink to="/settings" onClick={onNavigate} className="nav-item">
          <Settings2 size={18} />
          <span>Workspace settings</span>
        </NavLink>
        <Link to="/settings#support" onClick={onNavigate} className="nav-item">
          <LifeBuoy size={18} />
          <span>Help & account</span>
          <ArrowUpRight size={14} />
        </Link>
      </div>
      <div className="rail-signature" aria-hidden="true">
        <svg viewBox="0 0 200 160" fill="none">
          <path
            d="m100 5 85 75-85 75-85-75Zm0 24 60 51-60 51-60-51Zm0 25 32 26-32 26-32-26Z"
            stroke="currentColor"
          />
        </svg>
        <p>
          Your next move.
          <br />
          <span>Made with intention.</span>
        </p>
        <small>Ideas → evidence → decisions</small>
      </div>
    </>
  );
}
export function Shell() {
  const [menu, setMenu] = useState(false);
  const [profile, setProfile] = useState(false);
  const snapshot = useIdentity();
  const { identity } = useRuntime();
  const location = useLocation();
  const preferences = usePreferences();
  const routeName =
    items.find((item) => location.pathname.startsWith(item.to))?.label ?? 'Workspace';
  const name = snapshot.session?.displayName ?? 'Your account';
  useEffect(() => {
    if (location.hash !== '#support') return;
    const observer = new MutationObserver(() => focusSupport());
    function focusSupport() {
      const target = document.getElementById('support');
      if (!target) return false;
      observer.disconnect();
      target.scrollIntoView({ block: 'start' });
      target.focus({ preventScroll: true });
      return true;
    }
    if (!focusSupport()) observer.observe(document.body, { childList: true, subtree: true });
    return () => observer.disconnect();
  }, [location.pathname, location.hash]);
  let profileAction: ReactNode = (
    <Link className="button button-primary" to="/settings" onClick={() => setProfile(false)}>
      View setup
    </Link>
  );
  if (snapshot.session && identity.host?.signOut)
    profileAction = (
      <button
        className="button button-secondary"
        onClick={() => {
          setProfile(false);
          identity.clear();
          void identity.host?.signOut?.().catch(() => {
            /* Local identity remains cleared if host logout fails. */
          });
        }}
      >
        Sign out of workspace
      </button>
    );
  return (
    <div className="app-shell" data-density={preferences.density}>
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      <aside className="desktop-rail" aria-label="Workspace navigation">
        <Rail />
      </aside>
      <div className="main-frame">
        <header className="topbar">
          <div className="topbar-leading">
            <button
              className="icon-button mobile-menu"
              aria-label="Open navigation"
              onClick={() => setMenu(true)}
            >
              <Menu size={21} />
            </button>
            <span className="breadcrumb">
              Workspace <span aria-hidden="true">/</span> {routeName}
            </span>
          </div>
          <div className="topbar-actions">
            {snapshot.phase === 'authenticated' && identity.has('ads.read') && <NotificationBell />}
            <button
              className="account-button"
              onClick={() => setProfile(true)}
              aria-label="Open account menu"
            >
              <span className="avatar">
                {snapshot.session?.displayName?.slice(0, 2).toUpperCase() || 'MA'}
              </span>
              <span className="account-name" title={name}>
                {snapshot.session ? name : 'Workspace setup'}
              </span>
              <ChevronDown size={15} />
            </button>
          </div>
        </header>
        <main id="main-content" tabIndex={-1} key={snapshot.epoch}>
          <NetworkNotice />
          <Suspense fallback={<PageSkeleton label="Opening workspace view" />}>
            <Outlet />
          </Suspense>
        </main>
        <footer className="app-footer">
          <span>Maroc Affiliate · Ideas, evidence, decisions.</span>
          <span>
            MAD workspace <span aria-hidden="true">✳</span>
          </span>
        </footer>
      </div>
      <ConfirmDialog
        open={menu}
        onOpenChange={setMenu}
        title="Workspace navigation"
        description="Choose a workspace section."
      >
        <div className="mobile-rail">
          <Rail onNavigate={() => setMenu(false)} />
        </div>
      </ConfirmDialog>
      <ConfirmDialog
        open={profile}
        onOpenChange={setProfile}
        title={snapshot.session ? name : 'Your platform identity'}
        description={
          snapshot.session
            ? 'Access follows your current platform permissions.'
            : 'Use your existing Maroc Affiliate session to access seller data.'
        }
        footer={profileAction}
      >
        {snapshot.session ? (
          <dl className="fact-list">
            <div>
              <dt>Seller</dt>
              <dd>{snapshot.session.sellerName ?? snapshot.session.sellerId}</dd>
            </div>
            <div>
              <dt>Role</dt>
              <dd>
                {snapshot.session.roles.map((role) => role.replace('ads_', '')).join(', ') ||
                  'Custom permissions'}
              </dd>
            </div>
            <div>
              <dt>Platform admin</dt>
              <dd>{snapshot.session.isPlatformAdmin ? 'Yes' : 'No'}</dd>
            </div>
          </dl>
        ) : (
          <p>No separate login or advertising token is requested by this workspace.</p>
        )}
      </ConfirmDialog>
    </div>
  );
}
export function NotFound() {
  return (
    <div className="route-not-found">
      <span className="eyebrow">404 / Workspace</span>
      <h1>This page wandered off.</h1>
      <p>The requested workspace route could not be found.</p>
      <Link className="button button-primary" to="/dashboard">
        Back to overview
      </Link>
      <X className="not-found-art" aria-hidden="true" />
    </div>
  );
}
