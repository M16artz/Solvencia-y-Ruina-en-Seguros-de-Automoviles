import type { Schema } from '../../../api/client';
import type { Prima } from '../scenario';
import { GRID, INK, MUTED, VARIABLE, money } from './model';

const X0 = 84;
const X1 = 378;
const Y0 = 14;
const Y1 = 180;
const COLOR: Record<Prima, string> = { fija: INK, variable: VARIABLE };

interface PremiumChartProps {
  /** El mismo futuro con las dos primas, tal como lo devuelve el motor. */
  futures: Partial<Record<Prima, Schema['FuturoHistoria']>>;
  number: number;
  horizon: number;
  t: number;
}

/** Prima de cada año en el futuro destacado: la fija queda plana y la variable cambia. */
export function PremiumChart({ futures, number, horizon, t }: PremiumChartProps) {
  const series = (['fija', 'variable'] as Prima[]).flatMap((p) => {
    const f = futures[p];
    return f ? [{ p, f }] : [];
  });
  const all = series.flatMap((s) => s.f.primas_por_anio);
  const lo = all.length ? Math.min(...all) : 0;
  const hi = all.length ? Math.max(...all) : 1;
  const pad = (hi - lo || hi || 1) * 0.15;
  const min = lo - pad;
  const max = hi + pad * 2.5; // espacio arriba para el rótulo de la subida
  const x = (v: number) => X0 + (v / horizon) * (X1 - X0);
  const y = (v: number) => Y1 - ((v - min) / (max - min)) * (Y1 - Y0);

  const steps = (f: Schema['FuturoHistoria']) => {
    const end = Math.min(t, f.tiempo_ruina ?? horizon);
    const pts: string[] = [];
    f.primas_por_anio.forEach((r, k) => {
      if (k > end) return;
      pts.push(`${x(k).toFixed(1)},${y(r).toFixed(1)}`, `${x(Math.min(k + 1, end)).toFixed(1)},${y(r).toFixed(1)}`);
    });
    return pts.join(' ');
  };

  // La subida más grande de un año al siguiente en la variable, para señalarla.
  const v = futures.variable?.primas_por_anio ?? [];
  let raiseAt: number | null = null;
  let best = 0;
  for (let k = 1; k < v.length; k++)
    if (v[k] - v[k - 1] > best) {
      best = v[k] - v[k - 1];
      raiseAt = k;
    }
  const labelX = raiseAt === null ? 0 : Math.max(X0 + 120, Math.min(X1 - 120, x(raiseAt)));

  const label =
    `Prima cobrada cada año en el futuro nº ${number}. ` +
    series.map((s) => `${s.p}: ${s.f.primas_por_anio.map(money).join(', ')}`).join('; ') +
    '.';
  const ticks = Array.from({ length: horizon + 1 }, (_, k) => k);
  const levels = [...new Set([lo, hi])];

  return (
    <svg viewBox="0 0 390 210" role="img" aria-label={label}>
      {all.length > 0 &&
        levels.map((l) => (
          <g key={l}>
            <line x1={X0} x2={X1} y1={y(l)} y2={y(l)} stroke={GRID} />
            <text x={X0 - 10} y={y(l) + 5} fontSize={15} fill={MUTED} textAnchor="end">
              {money(l)}
            </text>
          </g>
        ))}
      {ticks.map((k) => (
        <text
          key={k}
          x={x(k)}
          y={204}
          fontSize={15}
          fill={MUTED}
          textAnchor={k === 0 ? 'start' : k === horizon ? 'end' : 'middle'}
        >
          {k === horizon ? `${k} años` : k}
        </text>
      ))}
      {series.map((s) => (
        <polyline
          key={s.p}
          data-politica={s.p}
          points={steps(s.f)}
          fill="none"
          stroke={COLOR[s.p]}
          strokeWidth={s.p === 'variable' ? 3.5 : 3}
        />
      ))}
      {raiseAt !== null && t >= raiseAt && (
        <g>
          <line
            x1={x(raiseAt)}
            x2={x(raiseAt)}
            y1={Y0 + 28}
            y2={y(v[raiseAt]) - 8}
            stroke={VARIABLE}
            strokeWidth={1.5}
            strokeDasharray="3 3"
          />
          <circle cx={x(raiseAt)} cy={y(v[raiseAt])} r={7} fill="#fffdf8" stroke={VARIABLE} strokeWidth={3} />
          <text x={labelX} y={Y0 + 22} fontSize={15} fontWeight={700} fill={VARIABLE} textAnchor="middle">
            sube a {money(v[raiseAt])} tras un mal año
          </text>
        </g>
      )}
    </svg>
  );
}
