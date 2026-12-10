import { useCallback, useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { parseScenario, scenarioQuery, type Scenario } from './scenario';

/** Escenario aplicado de la historia, guardado en la query de la URL. */
export function useStoryScenario() {
  const [params, setParams] = useSearchParams();
  const scenario = useMemo(() => parseScenario(params), [params]);
  const save = useCallback(
    (s: Scenario) =>
      setParams({ prima: s.prima, capital: String(s.capital) }, { replace: true }),
    [setParams],
  );
  return { scenario, save, query: scenarioQuery(scenario) };
}
