import { Bell } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useNotifications } from './queries';
export function NotificationBell() {
  const feed = useNotifications(true);
  const observedUnread = !!feed.data?.items.some((item) => item.read_at === null);
  return (
    <Link
      className="icon-button notification-bell"
      to="/notifications"
      aria-label={observedUnread ? 'Notifications: unread records observed' : 'Notifications'}
    >
      <Bell size={20} aria-hidden="true" />
      {observedUnread && <span className="notification-dot" aria-hidden="true" />}
    </Link>
  );
}
