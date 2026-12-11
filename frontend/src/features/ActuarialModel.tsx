import { useState } from 'react';
import { api } from '../api/client';
import { useConfig, useRun } from '../hooks/queries';
import { useLab } from '../stores/lab';
import {
  Panel,
  Formula,
  NumberControl,
  Metric,
  Feedback,
  MetadataView,
  Empty,
  fmt,
  percent,
  Notice,
} from '../components/ui';
import Chart, { colors } from '../components/ScientificChart';

export default function ActuarialModel() {
  const { capital, seed, mode, set } = useLab();
  const config = useConfig();
  const [term, setTerm] = useState('reserve');
  const run = useRun('actuarial', async (u: number) => api.actuarial(u));
  const trajectory = useRun('balance', async () =>
    api.trajectory({ capital, semilla: seed, politica: 'fija' }),
  );
  const d = run.data?.resultados;
  const r = trajectory.data?.resultados.series[0].resultado;
  return (
    <>
      <section className={`model-equation selected-${term}`}>
        <Formula
          tex={String.raw`\underbrace{U(t)}_{\text{reserva}}=\underbrace{u}_{\text{capital}}+\underbrace{\int_0^t c(s)\,ds}_{\text{primas}}-\underbrace{\sum_{i=1}^{N(t)}X_i}_{\text{reclamaciones}}`}
          explanation="Reserva en USD. Para prima fija, la integral es ct. La prima variable se mantiene por tramos y se recalcula al cambiar de año."
        />
        <div className="term-select" role="group" aria-label="Término de la ecuación">
          {[
            ['capital', 'Capital inicial'],
            ['premiums', 'Primas acumuladas'],
            ['claims', 'Reclamaciones'],
            ['reserve', 'Reserva y ruina'],
          ].map(([v, label]) => (
            <button key={v} aria-pressed={term === v} onClick={() => setTerm(v)}>
              {label}
            </button>
          ))}
        </div>
        <p className="term-description">
          {
            {
              capital: 'u es el capital disponible al comienzo del experimento.',
              premiums: 'Las primas se acumulan continuamente con la tasa aplicada en cada año.',
              claims: 'Cada Xᵢ reduce instantáneamente la reserva al ocurrir el siniestro.',
              reserve:
                'La primera reserva estrictamente negativa registra ruina histórica: una recuperación posterior no la elimina.',
            }[term]
          }
        </p>
      </section>
      <div className="lab-grid">
        <Panel title="Evaluar las políticas" className="controls-panel">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              run.mutate(capital);
            }}
          >
            <NumberControl
              label="Capital inicial"
              unit="USD"
              value={capital}
              onChange={(v) => set({ capital: v })}
              min={0}
              max={1000000}
              disabled={mode === 'official'}
            />
            <button className="button primary" disabled={run.isPending || mode === 'official'}>
              Evaluar modelo
            </button>
          </form>
          <Formula
            tex={String.raw`c_0=\lambda k\theta,\quad c_f=(1+\eta)c_0`}
            explanation="Prima pura y tasa fija en USD/año. El recargo de seguridad compara la tasa con el coste esperado anual."
          />
          <Formula
            tex={String.raw`c_v(U)=[1+\min(AU^B,1)]c_0`}
            explanation="Si U ≤ 0, la tasa satura en 2c₀. Se recalcula anualmente."
          />
          <p className="panel-note">
            A = {fmt(config.data?.coeficiente_a, 6)}; B = {config.data?.exponente_b ?? '—'}.
            Calibración De Vylder (ruina última; ajuste potencial aproximado).
          </p>
        </Panel>
        <Panel
          title="Tasa de prima frente a reserva"
          label="Evaluación del dominio"
          className="primary-visual"
        >
          {d ? (
            <>
              <div className="metrics-row">
                <Metric label="Prima pura" value={fmt(d.prima_pura)} unit="USD/año" />
                <Metric label="Recargo fijo" value={percent(d.recargo_fijo)} />
                <Metric
                  label="Tasa variable evaluada"
                  value={fmt(d.tasa_variable)}
                  unit="USD/año"
                  tone="variable"
                />
              </div>
              <Chart
                title="Políticas de primas"
                xLabel="Reserva al inicio del año (USD)"
                yLabel="Tasa de prima (USD/año)"
                data={[
                  {
                    type: 'scatter',
                    mode: 'lines+markers',
                    x: d.reservas,
                    y: d.tasas_fijas,
                    name: 'Prima fija',
                    line: { color: colors.fixed },
                    marker: { symbol: 'circle' },
                  },
                  {
                    type: 'scatter',
                    mode: 'lines+markers',
                    x: d.reservas,
                    y: d.tasas_variables,
                    name: 'Prima variable',
                    line: { color: colors.variable, dash: 'dash' },
                    marker: { symbol: 'diamond' },
                  },
                ]}
                table={{
                  headers: ['Reserva (USD)', 'Fija (USD/año)', 'Variable (USD/año)'],
                  rows: d.reservas.map((v, i) => [v, d.tasas_fijas[i], d.tasas_variables[i]]),
                }}
              />
            </>
          ) : (
            <Empty />
          )}
        </Panel>
      </div>
      <Feedback pending={run.isPending} error={run.error} />
      {run.data && run.data.configuracion.capitales[0] !== capital && (
        <Notice>
          Capital editado. La evaluación visible corresponde a{' '}
          {fmt(run.data.configuracion.capitales[0])} USD.
        </Notice>
      )}
      <Panel title="Balance de una trayectoria" label="Prima fija · Ejecución independiente">
        <button
          className="button secondary"
          disabled={trajectory.isPending || mode === 'official'}
          onClick={() => trajectory.mutate()}
        >
          Generar balance con el motor
        </button>
        <Feedback pending={trajectory.isPending} error={trajectory.error} />
        {r && trajectory.data && (
          <>
            <Chart
              title="Capital, entradas y salidas hasta T"
              xLabel="Componente"
              yLabel="USD"
              data={[
                {
                  type: 'waterfall',
                  x: [
                    'Capital inicial',
                    'Primas acumuladas',
                    'Siniestros acumulados',
                    'Reserva final',
                  ],
                  y: [
                    trajectory.data.configuracion.capitales[0],
                    r.total_primas,
                    -r.monto_total_siniestros,
                    0,
                  ],
                  measure: ['absolute', 'relative', 'relative', 'total'],
                  increasing: { marker: { color: colors.fixed } },
                  decreasing: { marker: { color: colors.danger } },
                  totals: { marker: { color: colors.variable } },
                },
              ]}
              table={{
                headers: ['Componente', 'USD'],
                rows: [
                  ['Capital inicial', trajectory.data.configuracion.capitales[0]],
                  ['Primas', r.total_primas],
                  ['Siniestros', r.monto_total_siniestros],
                  ['Capital final', r.capital_final],
                ],
              }}
            />
            <p>
              Historial: {r.cantidad_siniestros} siniestros.{' '}
              {r.hubo_ruina
                ? `Primera ruina en ${fmt(r.tiempo_ruina, 6)} años.`
                : 'No se observó ruina en esta trayectoria.'}
            </p>
          </>
        )}
      </Panel>
      <MetadataView data={run.data} />
      <MetadataView data={trajectory.data} />
    </>
  );
}
