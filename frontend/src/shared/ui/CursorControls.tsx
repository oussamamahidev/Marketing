import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
export function useCursor(name = 'cursor') {
  const [params, setParams] = useSearchParams();
  const cursor = params.get(name) ?? undefined;
  const fingerprint = [...params]
    .filter(([key]) => key !== name)
    .map(([key, value]) => `${key}=${value}`)
    .join('&');
  const [history, setHistory] = useState<{ fingerprint: string; pages: (string | undefined)[] }>({
    fingerprint,
    pages: [],
  });
  const pages = history.fingerprint === fingerprint ? history.pages : [];
  function move(value: string | undefined) {
    const next = new URLSearchParams(params);
    if (value) next.set(name, value);
    else next.delete(name);
    setParams(next);
  }
  return {
    cursor,
    hasPrevious: pages.length > 0,
    next(value: string) {
      setHistory({ fingerprint, pages: [...pages, cursor] });
      move(value);
    },
    previous() {
      setHistory({ fingerprint, pages: pages.slice(0, -1) });
      move(pages.at(-1));
    },
    first() {
      setHistory({ fingerprint, pages: [] });
      move(undefined);
    },
  };
}
export function CursorControls({
  navigation,
  next,
  pending,
  label = 'records',
}: {
  navigation: ReturnType<typeof useCursor>;
  next: string | null | undefined;
  pending: boolean;
  label?: string;
}) {
  return (
    <nav className="pagination" aria-label={`${label} pages`}>
      <button
        className="button button-secondary"
        disabled={pending || !navigation.hasPrevious}
        onClick={navigation.previous}
      >
        Previous
      </button>
      <span>Current page only</span>
      <button
        className="button button-secondary"
        disabled={pending || !next}
        onClick={() => next && navigation.next(next)}
      >
        Next
      </button>
      {navigation.cursor && (
        <button className="text-link" disabled={pending} onClick={navigation.first}>
          First page
        </button>
      )}
    </nav>
  );
}
