/**
 * Sparkline — lightweight zero-dependency SVG trend chart for live telemetry.
 */
import React, { useId } from 'react';

export default function Sparkline({
  data = [],
  label,
  unit = '',
  color = '#00d4ff',
  min: fixedMin,
  max: fixedMax,
  height = 30,
  decimals = 0,
}) {
  const gradId = useId();
  const valid = data.filter((v) => Number.isFinite(v));
  const latest = valid.length ? valid[valid.length - 1] : null;
  const width = 180;

  let points = '';
  let area = '';
  if (valid.length >= 2) {
    const min = fixedMin != null ? fixedMin : Math.min(...valid);
    const rawMax = fixedMax != null ? fixedMax : Math.max(...valid);
    const span = Math.max(rawMax - min, 1e-3);
    const coords = valid.map((val, idx) => {
      const x = (idx / (valid.length - 1)) * width;
      const y = height - 2 - ((val - min) / span) * (height - 4);
      return `${x.toFixed(1)},${Math.max(2, Math.min(height - 2, y)).toFixed(1)}`;
    });
    points = coords.join(' ');
    area = `0,${height} ${points} ${width},${height}`;
  }

  return (
    <div className="flex flex-col gap-1">
      {label && (
        <div className="flex items-center justify-between text-[10px] font-mono">
          <span className="text-ghost-muted uppercase tracking-wider">{label}</span>
          <span className="font-semibold text-ghost-text">
            {latest == null ? '—' : `${latest.toFixed(decimals)}${unit}`}
          </span>
        </div>
      )}
      <div className="w-full rounded bg-black/35 border border-ghost-border/50 px-1 py-0.5">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full block" style={{ height }}>
          <defs>
            <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={color} stopOpacity="0.32" />
              <stop offset="100%" stopColor={color} stopOpacity="0.02" />
            </linearGradient>
          </defs>
          {valid.length >= 2 ? (
            <>
              <polygon points={area} fill={`url(#${gradId})`} />
              <polyline
                fill="none"
                stroke={color}
                strokeWidth="1.6"
                strokeLinejoin="round"
                strokeLinecap="round"
                points={points}
              />
            </>
          ) : (
            <line
              x1="0"
              y1={height / 2}
              x2={width}
              y2={height / 2}
              stroke="#1a3a5c"
              strokeWidth="1"
              strokeDasharray="3 3"
            />
          )}
        </svg>
      </div>
    </div>
  );
}
