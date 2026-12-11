import { useMemo } from 'react';
import type { Schema } from '../../../api/client';
import { DANGER, GRID, INK, MONEY, MUTED, money, reserveAt, reservePath } from './model';

const W = 390;
const H = 210;
const L = 84;
const R = 12;
const T = 12;
const B = 30;

interface FanProps {
  futures: Schema['FuturoHistoria'][];
  highlight: number;
  horizon: number;
  /** Año de la reproducción. */
  t: number;
  yMin: number;
  yMax: number;
  label: string;
}

/** Abanico: los futuros del motor en el tiempo; verde si aguanta, rojo si toca $0. */
export function Fan({ futures, highlight, horizon, t, yMin, yMax, label }: FanProps) {
  const x = (v: number) => L + (v / horizon) * (W - L - R);
  const y = (v: number) =>
    T + ((yMax - Math.max(yMin, Math.min(yMax, v))) / (yMax - yMin)) * (H - T - B);
  const paths = useMemo(
    () => futures.map((f) => ({ f, pts: reservePath(f, horizon) })),
    [futures, horizon],
  );
  const grid: number[] = [];
  for (let v = 100000; v <= yMax; v += 100000) grid.push(v);
  const ticks = Array.from({ length: horizon + 1 }, (_, k) => k);
  const lines = paths.map(({ f, pts }) => {
    const end = f.tiempo_ruina ?? horizon;
    const tt = Math.min(t, end);
    const shown = pts.filter((p) => p[0] <= tt).map((p) => `${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`);
    shown.push(`${x(tt).toFixed(1)},${y(reserveAt(pts, tt)).toFixed(1)}`);
    const dead = f.tiempo_ruina !== null && t >= f.tiempo_ruina;
    const hi = f.replica === highlight;
    return { f, points: shown.join(' '), dead, hi };
  });
  const draw = (l: (typeof lines)[number]) => (
    <g key={l.f.replica}>
      <polyline
        points={l.points}
        fill="none"
        stroke={l.hi ? INK : l.dead ? DANGER : MONEY}
        strokeWidth={l.hi ? 3.5 : 1.5}
        strokeOpacity={l.hi ? 1 : 0.6}
        strokeLinejoin="round"
      />
      {l.dead && l.f.tiempo_ruina !== null && (
        <circle
          cx={x(l.f.tiempo_ruina)}
          cy={y(Math.max(0, yMin))}
          r={l.hi ? 7 : 4}
          fill={DANGER}
          stroke={l.hi ? INK : 'none'}
          strokeWidth={2}
        />
      )}
    </g>
  );
  return (
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label}>
      {ticks.map((k) => (
        <text
          key={k}
          x={x(k)}
          y={H - 6}
          fontSize={15}
          fill={MUTED}
          textAnchor={k === 0 ? 'start' : k === horizon ? 'end' : 'middle'}
        >
          {k === horizon ? `${k} años` : k}
        </text>
      ))}
      {grid.map((v) => (
        <g key={v}>
          <line x1={x(0)} x2={x(horizon)} y1={y(v)} y2={y(v)} stroke={GRID} />
          <text x={L - 10} y={y(v) + 5} fontSize={15} fill={MUTED} textAnchor="end">
            {money(v)}
          </text>
        </g>
      ))}
      {lines.filter((l) => !l.hi).map(draw)}
      <line x1={x(0)} x2={x(horizon)} y1={y(0)} y2={y(0)} stroke={DANGER} strokeWidth={2.5} />
      <text x={L - 10} y={y(0) + 5} fontSize={15} fontWeight={700} fill={DANGER} textAnchor="end">
        $0
      </text>
      {lines.filter((l) => l.hi).map(draw)}
    </svg>
  );
}
