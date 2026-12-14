import { useSyncExternalStore } from 'react';
import { onlineManager } from '@tanstack/react-query';
import { Notice } from './components';
export function NetworkNotice() {
  const online = useSyncExternalStore(
    (notify) => onlineManager.subscribe(notify),
    () => onlineManager.isOnline(),
  );
  return online ? null : (
    <Notice title="Your browser is offline" kind="warning">
      Reads may be unavailable. No action is queued for automatic submission when you reconnect.
      Check committed operation status before another attempt.
    </Notice>
  );
}
