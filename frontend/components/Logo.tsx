export function LogoMark({ size = 40 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <defs>
        <linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#1E88E5" />
          <stop offset="1" stopColor="#0B2545" />
        </linearGradient>
      </defs>
      <polygon points="32,3 57,17.5 57,46.5 32,61 7,46.5 7,17.5" fill="url(#lg)" />
      <g stroke="#fff" strokeWidth="2.2" fill="none" opacity="0.95">
        <ellipse cx="32" cy="32" rx="17" ry="6.5" />
        <ellipse cx="32" cy="32" rx="17" ry="6.5" transform="rotate(60 32 32)" />
        <ellipse cx="32" cy="32" rx="17" ry="6.5" transform="rotate(120 32 32)" />
      </g>
      <circle cx="32" cy="32" r="3.6" fill="#fff" />
    </svg>
  );
}

export function Logo({ size = 40, tagline = false }: { size?: number; tagline?: boolean }) {
  return (
    <span className="logo">
      <LogoMark size={size} />
      <span>
        <span className="logo-text">
          SABER <strong>CIENTÍFICO</strong>
        </span>
        {tagline && <span className="logo-tag">Todo o conhecimento científico em um só lugar</span>}
      </span>
    </span>
  );
}
