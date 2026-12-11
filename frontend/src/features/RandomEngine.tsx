import { useState } from 'react';
import { Play, RotateCcw, StepForward } from 'lucide-react';
import { api, type Sequence } from '../api/client';
import { useRun } from '../hooks/queries';
import { useLab } from '../stores/lab';
import {
  Panel,
  Formula,
  NumberControl,
  Metric,
  Empty,
  Feedback,
  MetadataView,
  fmt,
  Notice,
} from '../components/ui';
import Chart, { colors } from '../components/ScientificChart';

export default function RandomEngine() {
  const { seed, samples, mode, set } = useLab();
  const [offset, setOffset] = useState(0);
  const run = useRun<Sequence, { semilla: number; cantidad: number; desplazamiento: number }>(
    'random',
    api.sequence,
  );
  const data = run.data;
  const steps = data?.resultados.pasos ?? [];
  const last = steps.at(-1);
  function generate(n: number, next: number) {
    setOffset(next);
    run.mutate({ semilla: seed, cantidad: n, desplazamiento: next });
  }
  return (
    <>
      <div className="lab-grid">
        <Panel title="Park–Miller" label="LCG / 48271" className="controls-panel">
          <Formula
            tex={String.raw`z_{n+1}=(48271z_n)\bmod 2147483647`}
            explanation="Cada uniforme proviene del estado entero calculado por el generador Python."
          />
          <form
            onSubmit={(e) => {
              e.preventDefault();
              generate(samples, 0);
            }}
          >
            <NumberControl
              label="Semilla"
              value={seed}
              min={1}
              max={2147483646}
              onChange={(v) => {
                set({ seed: v });
                setOffset(0);
              }}
              disabled={mode === 'official'}
            />
            <NumberControl
              label="Tamaño de secuencia"
              value={samples}
              min={1}
              max={2000}
              onChange={(v) => set({ samples: v })}
              disabled={mode === 'official'}
            />
            <button className="button primary" disabled={run.isPending || mode === 'official'}>
              <Play size={17} aria-hidden="true" /> Generar secuencia
            </button>
          </form>
          <div className="button-row">
            <button
              className="button secondary"
              disabled={run.isPending || mode === 'official'}
              onClick={() => generate(1, data && data.semilla === seed ? offset + steps.length : 0)}
            >
              <StepForward size={17} aria-hidden="true" /> Siguiente valor
            </button>
            <button
              className="button secondary"
              onClick={() => {
                setOffset(0);
                run.reset();
              }}
            >
              <RotateCcw size={17} aria-hidden="true" /> Reiniciar
            </button>
          </div>
          <Metric label="Periodo teórico" value="2.147.483.646" unit="estados no nulos" />
        </Panel>
        <Panel
          title="Anatomía de una iteración"
          label="Estado real del generador"
          className="primary-visual"
        >
          {last ? (
            <>
              <div className="recurrence">
                <div>
                  <span>Estado anterior</span>
                  <strong>{last.anterior}</strong>
                </div>
                <span className="operation">
                  × 48271
                  <br />
                  mod 2147483647
                </span>
                <div>
                  <span>Estado siguiente</span>
                  <strong>{last.siguiente}</strong>
                </div>
              </div>
              <div className="metrics-row">
                <Metric
                  label="Uniforme obtenido"
                  value={fmt(last.uniforme, 10)}
                  unit="U ∈ (0,1)"
                  tone="fixed"
                />
                <Metric
                  label="Posición final"
                  value={offset + steps.length}
                  unit="transiciones desde la semilla"
                />
              </div>
              <Chart
                title="Secuencia de uniformes"
                xLabel="Iteración"
                yLabel="U (adimensional)"
                data={[
                  {
                    type: 'scatter',
                    mode: 'markers',
                    x: steps.map((_, i) => offset + i + 1),
                    y: steps.map((s) => s.uniforme),
                    marker: { color: colors.fixed, size: 5 },
                    name: 'LCG',
                  },
                ]}
                layout={{ yaxis: { range: [0, 1], title: { text: 'U (adimensional)' } } }}
                table={{
                  headers: ['n', 'Estado anterior', 'Estado siguiente', 'Uniforme'],
                  rows: steps
                    .slice(0, 100)
                    .map((s, i) => [offset + i + 1, s.anterior, s.siguiente, s.uniforme]),
                }}
              />
            </>
          ) : (
            <Empty />
          )}
        </Panel>
      </div>
      <Feedback pending={run.isPending} error={run.error} />
      {data && data.semilla !== seed && (
        <Notice>
          La secuencia visible conserva la semilla {data.semilla}. Genera otra secuencia para
          aplicar la semilla editada.
        </Notice>
      )}
      {steps.length > 1 && (
        <div className="two-col">
          <Panel title="Densidad empírica" label="Intervalo (0,1)">
            <Chart
              title="Uniformidad de la muestra"
              xLabel="U"
              yLabel="Densidad"
              data={[
                {
                  type: 'histogram',
                  x: steps.map((s) => s.uniforme),
                  histnorm: 'probability density',
                  marker: { color: colors.fixed },
                  name: 'Muestra',
                },
                {
                  type: 'scatter',
                  x: [0, 1],
                  y: [1, 1],
                  name: 'Uniforme teórica',
                  line: { color: colors.variable, dash: 'dash' },
                },
              ]}
            />
          </Panel>
          <Panel title="Pares consecutivos" label="Estructura del generador">
            <Chart
              title="Uₙ frente a Uₙ₊₁"
              xLabel="Uₙ"
              yLabel="Uₙ₊₁"
              data={[
                {
                  type: 'scatter',
                  mode: 'markers',
                  x: steps.slice(0, -1).map((s) => s.uniforme),
                  y: steps.slice(1).map((s) => s.uniforme),
                  marker: { color: colors.fixed, size: 5 },
                },
              ]}
            />
            <p className="panel-note">
              La inspección visual no prueba independencia. Consulta los contrastes en Validación.
            </p>
          </Panel>
        </div>
      )}
      <MetadataView data={data} />
    </>
  );
}
