import type { Schema } from '../../../api/client';
import type { Prima } from '../scenario';
import { useStoryFutures } from '../useStoryData';
import { money, per100, SVG_FONT } from './format';

/** Primeras 60 réplicas del motor: las mismas k del barrido, dibujadas desde sus eventos. */
const REPLICAS = Array.from({ length: 60 }, (_, k) => k);

const W = 560;
const H = 250;
const L = 84;
const R = 12;
const T = 12;
const B = 30;
const Y_MIN = -20000;
const Y_MAX = 250000;
const text = { fontFamily: SVG_FONT, fontSize: 15, style: { fontVariantNumeric: 'tabular-nums' } };

export interface WhyFanProps {
  capital: number;
  prima: Prima;
  /** Resultado del barrido para este capital si está en la malla; fuera de ella no hay ψ. */
  punto?: Schema['CapitalHistoria'];
}

/** Puntos de la reserva de un futuro a partir de sus eventos reales (sin inventar caminos). */
function path(f: Schema['FuturoHistoria'], start: number, horizon: number): [number, number][] {
  const pts: [number, number][] = [[0, start]];
  for (const e of f.eventos) pts.push([e.tiempo, e.reserva_anterior], [e.tiempo, e.reserva]);
  const end = f.tiempo_ruina ?? horizon;
  if (pts[pts.length - 1][0] < end) pts.push([end, f.capital_final]);
  return pts;
}

/** Abanico: la caja de varios futuros en el tiempo; verde si aguanta, roja si toca $0. */
export function WhyFan({ capital, prima, punto }: WhyFanProps) {
  const futures = useStoryFutures(capital, [prima], REPLICAS);
  const horizon = futures.data?.horizonte ?? 5;
  const x = (t: number) => L + (t / horizon) * (W - L - R);
  const y = (v: number) =>
    T + ((Y_MAX - Math.max(Y_MIN, Math.min(Y_MAX, v))) / (Y_MAX - Y_MIN)) * (H - T - B);
  const lines = futures.data?.resultados.futuros ?? [];
  const start = futures.data?.resultados.capital ?? capital;
  const ruined = lines.filter((f) => f.ruina).length;
  const years = Array.from({ length: Math.floor(horizon) + 1 }, (_, k) => k);
  const grid = [100000, 200000];

  return (
    <div className="col">
      <p className="col-label">{`Por qué: ${REPLICAS.length} futuros con ${money(capital)}`}</p>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Abanico: la caja de ${REPLICAS.length} futuros en ${horizon} años. Verde si aguanta, rojo si toca $0.`}
      >
        {years.map((k) => (
          <text
            {...text}
            key={k}
            x={x(k)}
            y={H - 6}
            fill="#4f5559"
            textAnchor={k === 0 ? 'start' : k === years.length - 1 ? 'end' : 'middle'}
          >
            {k === years.length - 1 ? `${k} años` : String(k)}
          </text>
        ))}
        {grid.map((v) => (
          <g key={v}>
            <line x1={x(0)} x2={x(horizon)} y1={y(v)} y2={y(v)} stroke="#e2dccd" />
            <text {...text} x={L - 10} y={y(v) + 5} fill="#4f5559" textAnchor="end">
              {money(v)}
            </text>
          </g>
        ))}
        <g>
          {lines.map((f) => (
            <polyline
              key={f.replica}
              points={path(f, start, horizon)
                .map(([t, v]) => `${x(t).toFixed(1)},${y(v).toFixed(1)}`)
                .join(' ')}
              fill="none"
              strokeWidth={1.5}
              strokeOpacity={0.6}
              strokeLinejoin="round"
              stroke={f.ruina ? '#b3261e' : '#2e8b5e'}
            />
          ))}
        </g>
        <line x1={x(0)} x2={x(horizon)} y1={y(0)} y2={y(0)} stroke="#b3261e" strokeWidth={2.5} />
        <text {...text} x={L - 10} y={y(0) + 5} fontWeight={700} fill="#b3261e" textAnchor="end">
          $0
        </text>
        {lines.map((f) =>
          f.tiempo_ruina === null ? null : (
            <circle
              key={f.replica}
              cx={x(f.tiempo_ruina)}
              cy={y(Math.max(0, Y_MIN))}
              r={4}
              fill="#b3261e"
            />
          ),
        )}
      </svg>
      {futures.isError ? (
        <p className="caption" role="alert">
          {`No se pudieron traer los futuros. ${futures.error.message}`}
        </p>
      ) : futures.isPending ? (
        <p className="caption">Trayendo los futuros del motor…</p>
      ) : (
        <p className="caption num">
          {`Con ${money(start)}: `}
          <b>{`${ruined} de estas ${lines.length} líneas`}</b>
          {' tocan $0 (rojo). '}
          {punto &&
            `En los ${punto.futuros.length} futuros quiebran ${per100(punto.probabilidad_ruina)} de cada 100.`}
        </p>
      )}
    </div>
  );
}
