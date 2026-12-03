import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { api, type Experiment, type Schema } from '../api/client';
import { useConfig, useRun } from '../hooks/queries';
import { useLab } from '../stores/lab';
import {
  Panel,
  Formula,
  NumberControl,
  Metric,
  Feedback,
  DataTable,
  MetadataView,
  Empty,
  Notice,
  fmt,
  percent,
} from '../components/ui';
import Chart, { colors } from '../components/ScientificChart';
import type { Data } from 'plotly.js-dist-min';

function useSelectedExperiment() {
  const { mode, selectedExperiment, set } = useLab();
  const list = useQuery({ queryKey: ['experiments'], queryFn: api.experiments });
  const id = selectedExperiment || list.data?.find((e) => e.clasificacion !== 'oficial')?.id || '';
  const query = useQuery({
    queryKey: mode === 'official' ? ['official'] : ['experiment', id],
    queryFn: () => (mode === 'official' ? api.official() : api.experiment(id)),
    enabled: mode === 'official' || !!id,
    retry: false,
  });
  return { list, query, id, select: (value: string) => set({ selectedExperiment: value }) };
}

function ExperimentSelector({ selected }: { selected: ReturnType<typeof useSelectedExperiment> }) {
  const mode = useLab((s) => s.mode);
  return (
    <>
      <label className="control experiment-select">
        Experimento visible
        <select
          value={mode === 'official' ? 'official' : selected.id}
          disabled={mode === 'official'}
          onChange={(e) => selected.select(e.target.value)}
        >
          {mode === 'official' ? (
            <option value="official">Resultados oficiales</option>
          ) : (
            <>
              <option value="">Seleccionar experimento</option>
              {selected.list.data
                ?.filter((e) => e.clasificacion !== 'oficial')
                .map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.clasificacion} · N={e.replicas} · {e.id.slice(0, 20)}
                  </option>
                ))}
            </>
          )}
        </select>
      </label>
      <Feedback pending={selected.query.isFetching} error={selected.query.error} />
      {selected.list.error && <Notice error>{selected.list.error.message}</Notice>}
    </>
  );
}

function ScenarioMetrics({ r }: { r: Schema['ResultadoExperimento'] }) {
  return (
    <>
      <div className="metrics-row">
        <Metric
          label="Probabilidad de ruina"
          value={percent(r.probabilidad_ruina)}
          tone={r.politica_primas === 'fija' ? 'fixed' : 'variable'}
        />
        <Metric
          label="IC Wilson del 95 %"
          value={`${percent(r.ic_inferior)} – ${percent(r.ic_superior)}`}
        />
        <Metric label="Ruinas / réplicas" value={`${r.cantidad_ruinas} / ${r.replicas}`} />
        <Metric label="Sin ruina" value={r.replicas - r.cantidad_ruinas} />
      </div>
      <div className="metrics-row">
        <Metric label="Error estándar" value={fmt(r.error_estandar, 7)} unit="probabilidad" />
        <Metric label="Capital final esperado" value={fmt(r.media_capital_final)} unit="USD" />
        <Metric
          label="Varianza del capital final"
          value={fmt(r.varianza_capital_final)}
          unit="USD²"
        />
        <Metric
          label="Tiempo medio de ruina"
          value={fmt(r.tiempo_medio_ruina, 6)}
          unit="años · condicionado a ruina"
        />
      </div>
    </>
  );
}

function ScenarioSelector({
  rows,
  selected,
  onChange,
}: {
  rows: Schema['ResultadoExperimento'][];
  selected: number;
  onChange: (i: number) => void;
}) {
  return (
    <label className="control scenario-select">
      Escenario inspeccionado
      <select
        value={Math.min(selected, rows.length - 1)}
        onChange={(e) => onChange(+e.target.value)}
      >
        {rows.map((r, i) => (
          <option key={i} value={i}>
            {r.politica_primas} · capital {fmt(r.capital_inicial)} USD · N={r.replicas}
          </option>
        ))}
      </select>
    </label>
  );
}

export function MonteCarlo() {
  const { seed, replicas, mode, set } = useLab();
  const selected = useSelectedExperiment();
  const [scenario, setScenario] = useState(0);
  const config = useConfig();
  const client = useQueryClient();
  const run = useRun('monte-carlo', async (body: Schema['MonteCarloSolicitud']) => {
    const data = await api.monteCarlo(body);
    client.setQueryData(['experiment', data.id], data);
    set({ selectedExperiment: data.id });
    void client.invalidateQueries({ queryKey: ['experiments'] });
    return data;
  });
  const data = selected.query.data;
  const rows = data?.resultados.barrido.resultados ?? [];
  const r = rows[Math.min(scenario, rows.length - 1)];
  const grid = config.data?.capitales.filter((_, i) => i % 2 === 0) ?? [
    0, 20000, 40000, 60000, 80000, 100000,
  ];
  return (
    <>
      <div className="lab-grid">
        <Panel
          title="Diseñar el experimento"
          label="Máximo 3.000 bloques"
          className="controls-panel"
        >
          <Formula
            tex={String.raw`\widehat\psi(u,T)=\frac{R}{N},\quad SE=\sqrt{\frac{\widehat\psi(1-\widehat\psi)}{N}}`}
            explanation="R cuenta réplicas con primera ruina hasta T. El intervalo Wilson evita un intervalo degenerado con cero ruinas."
          />
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setScenario(0);
              run.mutate({ semilla: seed, replicas, capitales: grid });
            }}
          >
            <NumberControl
              label="Semilla base"
              value={seed}
              min={1}
              max={2147483646}
              onChange={(v) => set({ seed: v })}
              disabled={mode === 'official'}
            />
            <NumberControl
              label="Réplicas por escenario"
              value={replicas}
              min={2}
              max={500}
              onChange={(v) => set({ replicas: v })}
              disabled={mode === 'official'}
            />
            <p>
              Malla didáctica: {grid.map((v) => fmt(v)).join(', ')} USD. Dos políticas con números
              aleatorios comunes.
            </p>
            <button className="button primary" disabled={run.isPending || mode === 'official'}>
              Ejecutar experimento pequeño
            </button>
          </form>
          <Feedback pending={run.isPending} error={run.error} />
          <Notice>
            Las corridas se ejecutan bajo demanda. Se retienen las últimas 12 en memoria; exporta el
            JSON para conservarlas.
          </Notice>
        </Panel>
        <Panel
          title="Convergencia del estimador"
          label={data?.clasificacion ?? 'Sin ejecución seleccionada'}
          className="primary-visual"
        >
          <ExperimentSelector selected={selected} />
          {r && data ? (
            <>
              <ScenarioSelector rows={rows} selected={scenario} onChange={setScenario} />
              <Chart
                title="Estimación por prefijos acumulados"
                xLabel="Réplicas acumuladas"
                yLabel="Probabilidad de ruina"
                data={[
                  {
                    type: 'scatter',
                    mode: 'lines+markers',
                    x: r.convergencia.map((p) => p[0]),
                    y: r.convergencia.map((p) => p[1]),
                    name: r.politica_primas,
                    line: { color: r.politica_primas === 'fija' ? colors.fixed : colors.variable },
                  },
                ]}
                layout={{
                  yaxis: {
                    range: [0, 1],
                    title: { text: 'Probabilidad de ruina' },
                    gridcolor: '#3a3e41',
                  },
                }}
                table={{
                  headers: ['Réplicas', 'Probabilidad'],
                  rows: r.convergencia.map((p) => [p[0], p[1]]),
                }}
              />
              <p className="panel-note">
                Prefijos dependientes. El contrato no suministra IC por prefijo; no se dibujan
                bandas de incertidumbre inventadas.
              </p>
              <p>
                Tiempo real de simulación: {fmt(data.resultados.segundos, 4)} s. Semilla:{' '}
                {data.semilla}. Horizonte: {data.horizonte} años.
              </p>
            </>
          ) : (
            <Empty>
              No hay un experimento seleccionado. Ejecuta uno pequeño o consulta un piloto guardado.
            </Empty>
          )}
        </Panel>
      </div>
      {r && (
        <>
          <Panel
            title="Riesgo e incertidumbre"
            label={`${r.politica_primas} / u=${fmt(r.capital_inicial)} USD`}
          >
            <ScenarioMetrics r={r} />
          </Panel>
          <Panel title="Dispersión del capital final" label={`N=${r.replicas}`}>
            <Chart
              title="Distribución experimental de U(T)"
              xLabel="Capital final (USD)"
              yLabel="Frecuencia (réplicas)"
              data={[
                {
                  type: 'histogram',
                  x: r.capitales_finales,
                  name: r.politica_primas,
                  marker: { color: r.politica_primas === 'fija' ? colors.fixed : colors.variable },
                },
              ]}
              table={{
                headers: ['Réplica', 'Capital final (USD)'],
                rows: r.capitales_finales.slice(0, 100).map((v, i) => [i + 1, v]),
              }}
            />
            <p className="panel-note">
              Tabla limitada a 100 réplicas; el JSON contiene la muestra completa. Las trayectorias
              completas no se almacenan en Monte Carlo.
            </p>
            <Link to="/simulation-engine" className="text-link">
              Explorar una trayectoria individual con semilla explícita
            </Link>
          </Panel>
        </>
      )}
      <MetadataView data={data} />
    </>
  );
}

export function RiskAnalysis() {
  const selected = useSelectedExperiment();
  const [scenario, setScenario] = useState(0);
  const data = selected.query.data;
  const rows = data?.resultados.barrido.resultados ?? [];
  const r = rows[Math.min(scenario, rows.length - 1)];
  const optimum = data?.resultados.barrido.capitales_optimos;
  const traces: Data[] = ['fija', 'variable'].map((policy) => {
    const rs = rows.filter((r) => r.politica_primas === policy);
    return {
      type: 'scatter',
      mode: 'markers',
      x: rs.map((r) => r.capital_inicial),
      y: rs.map((r) => r.probabilidad_ruina),
      name: policy === 'fija' ? 'Prima fija' : 'Prima variable',
      marker: {
        color: policy === 'fija' ? colors.fixed : colors.variable,
        size: 10,
        symbol: policy === 'fija' ? 'circle' : 'diamond',
      },
      error_y: {
        type: 'data',
        symmetric: false,
        array: rs.map((r) => r.ic_superior - r.probabilidad_ruina),
        arrayminus: rs.map((r) => r.probabilidad_ruina - r.ic_inferior),
        visible: true,
        thickness: 1.5,
        color: policy === 'fija' ? colors.fixed : colors.variable,
      },
    };
  });
  return (
    <>
      <div className="risk-header">
        <ExperimentSelector selected={selected} />
        <Notice>
          Se muestran puntos realmente simulados e IC Wilson. No se interpolan capitales óptimos ni
          se supone superioridad de una política.
        </Notice>
      </div>
      {data && rows.length ? (
        <>
          <div className="risk-grid">
            <Panel
              title="Probabilidad de ruina frente a capital"
              label={`T=${data.horizonte} años / ${data.clasificacion}`}
              className="risk-plot"
            >
              <Chart
                title="Riesgo hasta el horizonte de simulación"
                xLabel="Capital inicial (USD)"
                yLabel="Probabilidad de ruina"
                height={440}
                data={traces}
                layout={{
                  yaxis: {
                    range: [0, 1],
                    title: { text: 'Probabilidad de ruina' },
                    gridcolor: '#3a3e41',
                  },
                  shapes: [
                    {
                      type: 'line',
                      xref: 'paper',
                      x0: 0,
                      x1: 1,
                      y0: data.configuracion.umbral_ruina,
                      y1: data.configuracion.umbral_ruina,
                      line: { color: colors.danger, dash: 'dash' },
                    },
                  ],
                  annotations: [
                    {
                      xref: 'paper',
                      x: 1,
                      y: data.configuracion.umbral_ruina,
                      text: `Umbral ${percent(data.configuracion.umbral_ruina)}`,
                      showarrow: false,
                      yshift: 15,
                      font: { color: colors.danger },
                    },
                  ],
                }}
                table={{
                  headers: [
                    'Política',
                    'Capital (USD)',
                    'Ruinas',
                    'N',
                    'Probabilidad',
                    'Wilson inferior',
                    'Wilson superior',
                  ],
                  rows: rows.map((r) => [
                    r.politica_primas,
                    r.capital_inicial,
                    r.cantidad_ruinas,
                    r.replicas,
                    r.probabilidad_ruina,
                    r.ic_inferior,
                    r.ic_superior,
                  ]),
                }}
              />
            </Panel>
            <Panel title="Capital en la malla" label="Criterio puntual">
              <Metric
                label="Prima fija"
                value={
                  optimum?.por_politica?.fija === null
                    ? 'Sin capital en la malla'
                    : fmt(optimum?.por_politica?.fija)
                }
                unit="USD · estimador ≤ umbral"
                tone="fixed"
              />
              <Metric
                label="Prima variable"
                value={
                  optimum?.por_politica?.variable === null
                    ? 'Sin capital en la malla'
                    : fmt(optimum?.por_politica?.variable)
                }
                unit="USD · estimador ≤ umbral"
                tone="variable"
              />
              <Notice>
                Capital óptimo conservador: pendiente del análisis de Cael. No se calcula en
                presentación.
              </Notice>
              <p className="panel-note">
                La frontera vigente usa ≤; existe una discrepancia documental con &lt; pendiente de
                acuerdo científico.
              </p>
            </Panel>
          </div>
          <Panel title="Inspección del escenario" label="Resultados del barrido">
            <ScenarioSelector rows={rows} selected={scenario} onChange={setScenario} />
            {r && <ScenarioMetrics r={r} />}
          </Panel>
          <PairedComparison data={data} />
          <MetadataView data={data} />
        </>
      ) : (
        <Empty>
          Los resultados oficiales todavía no están disponibles. En modo didáctico, ejecuta un
          experimento en Monte Carlo o selecciona un piloto.
        </Empty>
      )}
    </>
  );
}

function PairedComparison({ data }: { data: Experiment }) {
  const comparison = data.resultados.barrido.comparacion;
  return (
    <Panel title="Comparación emparejada" label="Datos publicados por experimentación">
      <p>{comparison.emparejamiento ?? 'Emparejamiento no declarado en este resultado.'}</p>
      <DataTable
        caption="Diferencia de probabilidad emparejada (política A − política B); IC normal del 95 %"
        headers={[
          'Capital (USD)',
          'Política A',
          'Política B',
          'Diferencia de riesgo',
          'Error estándar',
          'IC inferior',
          'IC superior',
        ]}
        rows={comparison.diferencias_emparejadas.map((d) => [
          fmt(d.capital_inicial),
          d.politica_a,
          d.politica_b,
          percent(d.diferencia),
          fmt(d.error_estandar, 7),
          percent(d.ic_inferior),
          percent(d.ic_superior),
        ])}
      />
      <details>
        <summary>Contrato de comparación y diferencias de riesgo</summary>
        <pre>{JSON.stringify(data.resultados.barrido.comparacion, null, 2)}</pre>
      </details>
      <p className="panel-note">
        Las diferencias conservan la orientación publicada por el motor. La reducción de capital
        requerido permanece pendiente; no se recalcula aquí.
      </p>
    </Panel>
  );
}
