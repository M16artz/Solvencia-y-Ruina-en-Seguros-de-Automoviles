export type Prima = 'fija' | 'variable';

/** Escenario aplicado: lo que la historia simula. Viaja en la URL. */
export interface Scenario {
  prima: Prima;
  capital: number;
}

export const CAPITAL_MAX = 110000;
export const DEFAULT_SCENARIO: Scenario = { prima: 'fija', capital: 20000 };

export const MONEY_ERRORS = {
  empty: 'Escribe un monto, por ejemplo 25.000.',
  format: 'Usa solo números, sin centavos (por ejemplo 25.000).',
  max: 'El máximo es $110.000.',
} as const;

export type MoneyParse = { value: number } | { error: string };

/** Lee un monto entero en pesos: "25000", "25.000" o "$ 25.000". */
export function parseMoney(raw: string): MoneyParse {
  const s = raw.trim().replace(/^\$/, '').replace(/\s/g, '');
  if (s === '') return { error: MONEY_ERRORS.empty };
  if (!/^(\d{1,3}(\.\d{3})+|\d+)$/.test(s)) return { error: MONEY_ERRORS.format };
  const value = Number(s.replace(/\./g, ''));
  if (value > CAPITAL_MAX) return { error: MONEY_ERRORS.max };
  return { value };
}

/** Miles con punto (es): 110000 → "110.000". */
export function formatThousands(value: number): string {
  return Math.round(value)
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, '.');
}

export function parseScenario(params: URLSearchParams): Scenario {
  const prima: Prima = params.get('prima') === 'variable' ? 'variable' : 'fija';
  const raw = params.get('capital');
  const capital = raw !== null && /^\d+$/.test(raw) ? Number(raw) : NaN;
  return {
    prima,
    capital:
      Number.isInteger(capital) && capital >= 0 && capital <= CAPITAL_MAX
        ? capital
        : DEFAULT_SCENARIO.capital,
  };
}

export function scenarioQuery(s: Scenario): string {
  return `?prima=${s.prima}&capital=${s.capital}`;
}
