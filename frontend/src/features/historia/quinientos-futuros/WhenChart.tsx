import { useMemo } from 'react';
import { dec1 } from './data';

const WL = 132;
const WR = 792;
const WT = 10;
const WB = 130;
const TEXT = { fontSize: 15, fill: '#4f5559' } as const;

export interface WhenChartProps {
  ruinTimes: (number | null)[];
  horizon: number;
  /** Meta del motor, en "de cada 100". */
  goal: number;
  t: number;
}

/** ¿Cuándo quiebran? Quiebras acumuladas (de cada 100) contra el tiempo; crece con la reproducción. */
export function WhenChart({ ruinTimes, horizon, goal, t }: WhenChartProps) {
  const n = ruinTimes.length;
  const times = useMemo(
    () => ruinTimes.filter((r): r is number => r !== null).sort((a, b) => a - b),
    [ruinTimes],
  );
  const per100 = (k: number) => (n ? (k / n) * 100 : 0);
  const top = Math.max(10, Math.ceil((per100(times.length) * 1.15) / 10) * 10);
  const x = (v: number) => WL + (v / horizon) * (WR - WL);
  const y = (v: number) => WB - (Math.min(v, top) / top) * (WB - WT);

  const pts: [number, number][] = [[x(0), y(0)]];
  let k = 0;
  for (const r of times) {
    if (r > t) break;
    pts.push([x(r), y(per100(k))]);
    k++;
    pts.push([x(r), y(per100(k))]);
  }
  pts.push([x(t), y(per100(k))]);
  const fmt = (p: [number, number]) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`;
  const hx = x(t);
  const hy = y(per100(k));
  const right = hx > WR - 120;
  const years = Array.from({ length: Math.floor(horizon) + 1 }, (_, i) => i);

  return (
    <svg
      className="when"
      viewBox="0 0 800 160"
      role="img"
      aria-label={`Línea que sube cada vez que quiebra una aseguradora, de año 0 a año ${horizon}, con la meta de ${goal} de cada 100.`}
    >
      {[top / 2, top].map((g) => (
        <g key={g}>
          <line x1={WL} x2={WR} y1={y(g)} y2={y(g)} stroke="#e2dccd" />
          <text {...TEXT} x={WL - 10} y={y(g) + 5} textAnchor="end">
            {g} de 100
          </text>
        </g>
      ))}
      {years.map((yr) => (
        <text
          key={yr}
          {...TEXT}
          x={x(yr)}
          y={154}
          textAnchor={yr === 0 ? 'start' : yr === years.length - 1 ? 'end' : 'middle'}
        >
          {yr === years.length - 1 ? `${yr} años` : yr}
        </text>
      ))}
      <line x1={WL} x2={WR} y1={WB} y2={WB} stroke="#1d1f21" strokeWidth={2} />
      <line
        x1={WL}
        x2={WR}
        y1={y(goal)}
        y2={y(goal)}
        stroke="#1d6b45"
        strokeWidth={2.5}
        strokeDasharray="8 6"
      />
      <text {...TEXT} x={WL - 10} y={y(goal) + 5} fontWeight={700} fill="#1d6b45" textAnchor="end">
        meta: {goal} de 100
      </text>
      <path
        fill="#f6dedb"
        d={`M ${x(0)} ${y(0)} ${pts.map((p) => `L ${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(' ')} L ${hx.toFixed(1)} ${y(0)} Z`}
      />
      <polyline
        fill="none"
        stroke="#b3261e"
        strokeWidth={3}
        strokeLinejoin="round"
        points={pts.map(fmt).join(' ')}
      />
      <line
        x1={hx}
        x2={hx}
        y1={WT}
        y2={WB}
        stroke="#1d1f21"
        strokeWidth={1.5}
        strokeDasharray="3 4"
      />
      <circle cx={hx} cy={hy} r={6} fill="#b3261e" stroke="#fffdf8" strokeWidth={2} />
      <text
        x={hx + (right ? -12 : 12)}
        y={hy - 10}
        textAnchor={right ? 'end' : 'start'}
        fontSize={16}
        fontWeight={700}
        fill="#b3261e"
      >
        {dec1(per100(k)).replace(',0', '')} de 100
      </text>
    </svg>
  );
}
