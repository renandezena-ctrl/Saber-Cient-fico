export function BarChart({ data, label }: { data: { x: string | number; y: number }[]; label: string }) {
  if (!data.length) return <p className="muted">Sem dados.</p>;
  const max = Math.max(...data.map((d) => d.y)) || 1;
  const w = 640, h = 220, pad = 52, bw = (w - pad * 2) / data.length;
  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${w} ${h + 30}`} role="img" aria-label={label}>
        {[0, 0.5, 1].map((t) => (
          <g key={t}>
            <line x1={pad} x2={w - pad} y1={h - (h - 20) * t} y2={h - (h - 20) * t} stroke="#E3E8EF" />
            <text x={pad - 6} y={h - (h - 20) * t + 4} textAnchor="end" fontSize="10" fill="#5B6B80">
              {Math.round(max * t).toLocaleString("pt-BR")}
            </text>
          </g>
        ))}
        {data.map((d, i) => {
          const bh = ((h - 20) * d.y) / max;
          return (
            <g key={String(d.x)}>
              <rect x={pad + i * bw + 2} y={h - bh} width={Math.max(bw - 4, 2)} height={bh} rx="2" fill="#1E88E5">
                <title>{`${d.x}: ${d.y.toLocaleString("pt-BR")}`}</title>
              </rect>
              {(data.length <= 12 || i % 2 === 0) && (
                <text x={pad + i * bw + bw / 2} y={h + 16} textAnchor="middle" fontSize="10" fill="#5B6B80">
                  {d.x}
                </text>
              )}
            </g>
          );
        })}
      </svg>
      <figcaption>{label}</figcaption>
    </figure>
  );
}
