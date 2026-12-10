import type { KeyboardEvent } from 'react';
import type { Schema } from '../../../api/client';
import { money, per100, SVG_FONT } from './format';

type Capital = Schema['CapitalHistoria'];

export interface SweepBarsProps {
  /** Capitales del barrido del motor, en el orden de la malla. */
  capitales: Capital[];
  /** Cuántos capitales ya se revelaron en la reproducción. */
  revealed: number;
  /** Capital mínimo que cumple la meta según el motor (u*), o null si ninguno alcanza. */
  optimo: number | null;
  umbral: number;
  /** Capital tipeado del escenario; puede caer entre dos capitales de la malla. */
  capital: number;
  onPick: (capital: number) => void;
}

const W = 664;
const H = 252;
const X0 = 118;
const X1 = 656;
const PT = 44;
const PB = 196;
const BW = 30;
const y = (p: number) => PB - Math.min(1, Math.max(0, p)) * (PB - PT);
const text = { fontFamily: SVG_FONT, fontSize: 15, style: { fontVariantNumeric: 'tabular-nums' } };

/** Barras: de cada 100 futuros, cuántos quiebran con cada capital (números del motor). */
export function SweepBars({ capitales, revealed, optimo, umbral, capital, onPick }: SweepBarsProps) {
  const n = capitales.length;
  const slot = (X1 - X0) / n;
  const cx = (i: number) => X0 + slot * (i + 0.5);
  const finished = revealed >= n;
  const bi = finished && optimo !== null ? capitales.findIndex((c) => c.capital === optimo) : -1;
  const values = capitales.map((c) => c.capital);

  // Posición del capital tipeado: en la malla se sombrea su columna; fuera, una línea entre vecinos.
  const onGrid = values.indexOf(capital);
  const upper = values.findIndex((v) => v > capital);
  let markX: number;
  if (onGrid >= 0) markX = cx(onGrid);
  else if (upper <= 0) markX = upper === 0 ? cx(0) : cx(n - 1);
  else
    markX =
      cx(upper - 1) + ((capital - values[upper - 1]) / (values[upper] - values[upper - 1])) * slot;
  const neighbours =
    onGrid < 0 && upper > 0
      ? `, entre ${money(values[upper - 1])} y ${money(values[upper])}`
      : '';

  const edge = X0 + slot * (bi >= 0 ? bi : n);
  const shownValue = (i: number) =>
    finished ? i === bi || i === bi - 1 || (bi < 0 && i === n - 1) : i === revealed - 1;

  const pick = (v: number) => (e: KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onPick(v);
    }
  };

  return (
    <svg viewBox={`0 0 ${W} ${H}`} aria-labelledby="cc-bars-desc">
      <desc id="cc-bars-desc">
        {`Barras: de cada 100 futuros, cuántos quiebran para cada dinero inicial de ${money(values[0])} a ${money(values[n - 1])}. Línea punteada: meta de ${per100(umbral)} de cada 100. Toca una barra para usar ese dinero. Tu dinero: ${money(capital)}${neighbours}.`}
      </desc>
      {[1, 0.5].map((g) => (
        <g key={g}>
          <line x1={X0} x2={X1} y1={y(g)} y2={y(g)} stroke="#e2dccd" />
          <text {...text} x={X0 - 10} y={y(g) + 5} fill="#4f5559" textAnchor="end">
            {`${g * 100} de 100`}
          </text>
        </g>
      ))}
      {onGrid >= 0 && (
        <rect
          x={markX - (slot - 2) / 2}
          y={PT - 8}
          width={slot - 2}
          height={PB - PT + 36}
          rx={8}
          fill="#ece7db"
        />
      )}
      {capitales.map((c, i) => {
        const x = cx(i) - BW / 2;
        if (i >= revealed)
          return (
            <rect
              key={c.capital}
              x={x}
              y={PT}
              width={BW}
              height={PB - PT}
              rx={4}
              fill="none"
              stroke="#d9d2c3"
              strokeDasharray="3 4"
            />
          );
        const p = c.probabilidad_ruina;
        const fill = i === bi ? '#1d6b45' : p <= umbral ? '#7fbf9a' : '#c9564d';
        const label =
          `${money(c.capital)}: quiebran ${per100(p)} de cada 100 ` +
          `(entre ${per100(c.ic_inferior)} y ${per100(c.ic_superior)})` +
          (i === bi ? ' · el mínimo que cumple la meta' : '');
        return (
          <g key={c.capital} role="img" aria-label={label}>
            <rect x={x} y={y(p)} width={BW} height={PB - y(p)} rx={4} fill={fill} />
            <g stroke="#1d1f21" strokeWidth={1.5}>
              <line x1={cx(i)} x2={cx(i)} y1={y(c.ic_inferior)} y2={y(c.ic_superior)} />
              <line x1={cx(i) - 5} x2={cx(i) + 5} y1={y(c.ic_inferior)} y2={y(c.ic_inferior)} />
              <line x1={cx(i) - 5} x2={cx(i) + 5} y1={y(c.ic_superior)} y2={y(c.ic_superior)} />
            </g>
            {shownValue(i) && (
              <text
                {...text}
                x={cx(i)}
                y={Math.min(y(c.ic_superior), y(umbral)) - 8}
                fontWeight={700}
                fill="#1d1f21"
                textAnchor="middle"
              >
                {per100(p)}
              </text>
            )}
          </g>
        );
      })}
      <line x1={X0} x2={X1} y1={PB} y2={PB} stroke="#1d1f21" strokeWidth={2} />
      <line
        x1={X0}
        x2={X1}
        y1={y(umbral)}
        y2={y(umbral)}
        stroke="#1d6b45"
        strokeWidth={2.5}
        strokeDasharray="8 6"
      />
      <text {...text} x={X0 - 10} y={y(umbral) + 5} fontWeight={700} fill="#1d6b45" textAnchor="end">
        {`meta: ${per100(umbral)} de 100`}
      </text>
      <text {...text} x={X0 - 10} y={PB + 24} fill="#4f5559" textAnchor="end">
        miles de USD
      </text>
      {capitales.map((c, i) => (
        <text
          {...text}
          key={c.capital}
          x={cx(i)}
          y={PB + 24}
          fontWeight={i === bi ? 700 : 400}
          fill={i === bi ? '#1d6b45' : '#4f5559'}
          textAnchor="middle"
        >
          {String(c.capital / 1000)}
        </text>
      ))}
      {onGrid < 0 && (
        <line
          x1={markX}
          x2={markX}
          y1={PT - 8}
          y2={PB + 4}
          stroke="#1d1f21"
          strokeWidth={2}
          strokeDasharray="5 5"
        />
      )}
      <text
        {...text}
        x={Math.min(X1, Math.max(X0, markX))}
        y={PB + 48}
        fontWeight={700}
        fill="#1d1f21"
        textAnchor={markX < X0 + 60 ? 'start' : markX > X1 - 60 ? 'end' : 'middle'}
      >
        {`Tu dinero: ${money(capital)}`}
      </text>
      {finished && (
        <g>
          {bi !== 0 && (
            <>
              <path
                d={`M ${X0 + 2} 30 V 24 H ${edge - 4} V 30`}
                stroke="#b3261e"
                strokeWidth={2.5}
                fill="none"
              />
              <text
                {...text}
                x={bi < 0 || bi >= 3 ? (X0 + edge) / 2 : X0}
                y={16}
                fontWeight={700}
                fill="#b3261e"
                textAnchor={bi < 0 || bi >= 3 ? 'middle' : 'start'}
              >
                No alcanza
              </text>
            </>
          )}
          {bi >= 0 && (
            <>
              <path
                d={`M ${edge + 4} 30 V 24 H ${X1 - 2} V 30`}
                stroke="#1d6b45"
                strokeWidth={2.5}
                fill="none"
              />
              <text
                {...text}
                x={(edge + X1) / 2 + (bi < 3 ? 40 : 0)}
                y={16}
                fontWeight={700}
                fill="#1d6b45"
                textAnchor="middle"
              >
                Cumple la meta
              </text>
            </>
          )}
        </g>
      )}
      {capitales.map((c, i) => (
        <rect
          key={c.capital}
          className="hit"
          x={cx(i) - slot / 2 + 1}
          y={PT - 8}
          width={slot - 2}
          height={PB - PT + 36}
          rx={8}
          tabIndex={0}
          role="button"
          aria-label={`Ver el abanico con ${money(c.capital)}`}
          onClick={() => onPick(c.capital)}
          onKeyDown={pick(c.capital)}
        />
      ))}
    </svg>
  );
}
