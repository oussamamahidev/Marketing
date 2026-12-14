export function BrandMark({ className = '' }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <path d="m20 4 6 10 10 6-10 6-6 10-6-10L4 20l10-6Z" stroke="currentColor" strokeWidth="1.5" />
      <path d="M9 9h22v22H9Z" stroke="currentColor" strokeWidth="1.5" />
      <circle cx="20" cy="20" r="3" stroke="currentColor" strokeWidth="1.5" />
    </svg>
  );
}
export function StudioArtwork() {
  return (
    <svg className="studio-art" viewBox="0 0 300 260" fill="none" aria-hidden="true">
      <g stroke="var(--art-line)" strokeWidth="1.4">
        {[70, 90, 110, 130].map((r) => (
          <path key={r} d={`M${150 - r} 290V155a${r} ${r} 0 0 1 ${r * 2} 0v135`} />
        ))}
        <path d="M95 230h110" />
      </g>
      <path d="m150 15 44 44-44 44-44-44Z" stroke="var(--saffron)" strokeWidth="1.4" />
      <circle cx="150" cy="59" r="15" fill="var(--saffron)" />
    </svg>
  );
}
