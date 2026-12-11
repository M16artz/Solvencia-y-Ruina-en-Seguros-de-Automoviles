import type { StorySweep } from '../../../api/client';
import type { Scenario } from '../scenario';

/** Lo que muestra el paso 2: los futuros del motor para una política y un capital de la grilla. */
export interface FuturesView {
  /** Capital de la grilla del barrido cuyos futuros se muestran. */
  gridCapital: number;
  /** Momento de quiebra de cada futuro, en años; null si aguanta todo el horizonte. */
  ruinTimes: (number | null)[];
  /** Quiebras y probabilidad de quiebra que entrega el motor para ese capital. */
  ruinas: number;
  probabilidad: number;
  umbral: number;
  horizonte: number;
}

/** Capital de la grilla más cercano por abajo (la grilla parte en 0). */
export function gridCapitalFor(capitales: number[], capital: number): number {
  let chosen = capitales[0];
  for (const c of capitales) if (c <= capital && c > chosen) chosen = c;
  return chosen;
}

export function selectFutures(sweep: StorySweep, scenario: Scenario): FuturesView | null {
  const r = sweep.resultados;
  const gridCapital = gridCapitalFor(r.capitales, scenario.capital);
  const politica = r.politicas.find((p) => p.politica === scenario.prima);
  const data = politica?.capitales.find((c) => c.capital === gridCapital);
  if (!data) return null;
  return {
    gridCapital,
    ruinTimes: data.futuros.map((f) => f.tiempo_ruina),
    ruinas: data.ruinas,
    probabilidad: data.probabilidad_ruina,
    umbral: r.umbral_ruina,
    horizonte: sweep.horizonte,
  };
}

/** ¿Ya quebró este futuro en el momento t? */
export const ruinedBy = (ruinTime: number | null, t: number) => ruinTime !== null && ruinTime <= t;

/** Coma decimal con un decimal: 2.5 → "2,5". */
export const dec1 = (v: number) => v.toFixed(1).replace('.', ',');
