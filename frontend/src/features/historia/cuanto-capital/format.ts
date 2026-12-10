import { formatThousands } from '../scenario';

/** Dinero en pesos con miles con punto: -800 → "−$800". */
export const money = (v: number) => `${v < 0 ? '−' : ''}$${formatThousands(Math.abs(v))}`;

/** Proporción del motor como "de cada 100", con un decimal solo si hace falta: 0,456 → "45,6". */
export function per100(p: number): string {
  const v = Math.round(p * 1000) / 10;
  return Number.isInteger(v) ? String(v) : v.toFixed(1).replace('.', ',');
}

export const SVG_FONT =
  "'Atkinson Hyperlegible Next', 'Atkinson Hyperlegible', Inter, system-ui, sans-serif";
