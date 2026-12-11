import type { Schema } from '../../../api/client';
import type { Prima } from '../scenario';
import { formatThousands } from '../scenario';

export const POLITICAS: Prima[] = ['fija', 'variable'];
/** Futuros dibujados en cada abanico: los primeros 60 de los 500 (la API acepta hasta 100). */
export const FAN_REPLICAS = Array.from({ length: 60 }, (_, i) => i);
/** Futuro destacado en negro y en el gráfico de primas: el nº 25. */
export const HIGHLIGHT = 24;

/** Colores de la maqueta para los atributos SVG (no leen variables CSS de forma fiable). */
export const INK = '#1d1f21';
export const VARIABLE = '#0f5f5a';
export const DANGER = '#b3261e';
export const MONEY = '#2e8b5e';
export const MUTED = '#4f5559';
export const GRID = '#e2dccd';

export const money = (v: number) => `${v < 0 ? '−' : ''}$${formatThousands(Math.abs(v))}`;
export const dec1 = (v: number) => v.toFixed(1).replace('.', ',');
/** Años de la reproducción: "1", "1,5". */
export const year = (v: number) => (Number.isInteger(v) ? String(v) : dec1(v));
export const percent = (v: number) => `${dec1(v * 100)} %`;

/** Índice del capital probado más cercano por debajo del tipeado. */
export function gridIndex(capitales: number[], capital: number): number {
  let index = 0;
  capitales.forEach((c, i) => {
    if (c <= capital) index = i;
  });
  return index;
}

export interface PolicyView {
  politica: Prima;
  /** Lo que informa el motor para el capital de la malla. */
  point: Schema['CapitalHistoria'];
  capitales: Schema['CapitalHistoria'][];
  /** Capital mínimo suficiente del motor e índice en la malla (null: no alcanza la meta). */
  optimo: number | null;
  optimoIndex: number | null;
  /** Promedio, entre los futuros del motor, de la prima media anual con el capital mínimo. */
  primaMedia: number | null;
}

/** Datos de una prima tal como vienen de la API; sólo se promedian valores ya calculados. */
export function policyView(sweep: Schema['HistoriaBarrido'], politica: Prima, index: number) {
  const p = sweep.politicas.find((x) => x.politica === politica);
  if (!p) return null;
  const optimoIndex =
    p.capital_optimo === null ? null : p.capitales.findIndex((c) => c.capital === p.capital_optimo);
  const futuros = optimoIndex === null || optimoIndex < 0 ? null : p.capitales[optimoIndex].futuros;
  const view: PolicyView = {
    politica,
    point: p.capitales[index],
    capitales: p.capitales,
    optimo: p.capital_optimo,
    optimoIndex: optimoIndex !== null && optimoIndex >= 0 ? optimoIndex : null,
    primaMedia:
      futuros && futuros.length
        ? futuros.reduce((s, f) => s + f.prima_media_anual, 0) / futuros.length
        : null,
  };
  return view;
}

/** Quiebras hasta el año t, contadas desde el tiempo de quiebra de cada futuro del motor. */
export const ruinedBy = (futuros: Schema['FuturoResumen'][], t: number) =>
  futuros.filter((f) => f.tiempo_ruina !== null && f.tiempo_ruina <= t).length;

/** Quiebras entre los n primeros futuros de un capital. */
export const ruinedAmongFirst = (futuros: Schema['FuturoResumen'][], n: number) =>
  futuros.slice(0, n).filter((f) => f.ruina).length;

/** Puntos (tiempo, reserva) de un futuro del motor, hasta su quiebra. */
export function reservePath(f: Schema['FuturoHistoria'], horizon: number): [number, number][] {
  const end = f.tiempo_ruina ?? horizon;
  const pts: [number, number][] = [];
  for (const e of f.eventos) {
    if (e.tiempo > end) break;
    if (e.evento !== 'inicio') pts.push([e.tiempo, e.reserva_anterior]);
    pts.push([e.tiempo, e.reserva]);
  }
  return pts;
}

/** Reserva dibujada en t: la línea entre dos eventos del motor (sólo geometría de dibujo). */
export function reserveAt(pts: [number, number][], t: number): number {
  let i = 0;
  while (i + 1 < pts.length && pts[i + 1][0] <= t) i++;
  const a = pts[i];
  const b = pts[i + 1];
  if (!b || b[0] === a[0]) return a[1];
  return a[1] + ((b[1] - a[1]) * (t - a[0])) / (b[0] - a[0]);
}
