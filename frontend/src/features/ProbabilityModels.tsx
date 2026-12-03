import { useState } from 'react';
import { Play, StepForward } from 'lucide-react';
import { api, type Distribution } from '../api/client';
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
  Notice,
  fmt,
  percent,
} from '../components/ui';
import Chart, { colors } from '../components/ScientificChart';

export default function ProbabilityModels() {
  const [kind, setKind] = useState<'exponential' | 'gamma'>('exponential');
  const [lambda, setLambda] = useState(20);
  const [shape, setShape] = useState(2);
  const [scale, setScale] = useState(1500);
  const [step, setStep] = useState(0);
  const { seed, samples, mode, set } = useLab();
  const run = useRun<Distribution, { kind: 'exponential' | 'gamma'; trace: boolean }>(
    'distribution',
    ({ kind, trace }) =>
      api.distribution(
        kind,
        { semilla: seed, cantidad: samples, tasa: lambda, forma: shape, escala: scale },
        trace,
      ),
  );
  const d = run.data?.resultados;
  const actualKind = run.variables?.kind;
  const isExp = actualKind === 'exponential';
  const point = d?.traza[step];
  const disabled = mode === 'official' || run.isPending;
  return (
    <>
      <div className="tab-strip" role="group" aria-label="Laboratorio de distribución">
        <button
          aria-pressed={kind === 'exponential'}
          className={kind === 'exponential' ? 'active' : ''}
          onClick={() => {
            setKind('exponential');
            run.reset();
            setStep(0);
          }}
        >
          Exponencial <small>Tiempo entre siniestros</small>
        </button>
        <button
          aria-pressed={kind === 'gamma'}
          className={kind === 'gamma' ? 'active' : ''}
          onClick={() => {
            setKind('gamma');
            run.reset();
            setStep(0);
          }}
        >
          Gamma <small>Severidad de reclamaciones</small>
        </button>
      </div>
      <div className="lab-grid">
        <Panel
          title={kind === 'exponential' ? 'Transformada inversa' : 'Aceptación–rechazo'}
          label="Algoritmo Python"
          className="controls-panel"
        >
          <Formula
            tex={
              kind === 'exponential'
                ? String.raw`T=-\frac{\ln U}{\lambda}`
                : String.raw`V\leq\frac{f(Y)}{Mg(Y)},\quad X=\theta Y`
            }
            explanation={
              kind === 'exponential'
                ? 'El algoritmo invierte la supervivencia S(t)=exp(−λt), no la CDF.'
                : 'Propuesta estandarizada Y ~ Exp(media k). Escala final X = θY; k ≥ 1.'
            }
          />
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setStep(0);
              run.mutate({ kind, trace: false });
            }}
          >
            <NumberControl
              label="Semilla"
              value={seed}
              onChange={(v) => set({ seed: v })}
              min={1}
              max={2147483646}
              disabled={mode === 'official'}
            />
            <NumberControl
              label="Muestras"
              value={samples}
              onChange={(v) => set({ samples: v })}
              min={2}
              max={2000}
              disabled={mode === 'official'}
            />
            {kind === 'exponential' ? (
              <NumberControl
                label="Tasa λ"
                unit="año⁻¹"
                value={lambda}
                onChange={setLambda}
                min={0.01}
                max={100}
                step={0.01}
                disabled={mode === 'official'}
              />
            ) : (
              <>
                <NumberControl
                  label="Forma k"
                  value={shape}
                  onChange={setShape}
                  min={1}
                  max={20}
                  step={0.1}
                  disabled={mode === 'official'}
                />
                <NumberControl
                  label="Escala θ"
                  unit="USD"
                  value={scale}
                  onChange={setScale}
                  min={0.01}
                  max={100000}
                  step={0.01}
                  disabled={mode === 'official'}
                />
              </>
            )}
            <button className="button primary" disabled={disabled}>
              <Play size={17} aria-hidden="true" /> Generar muestras{' '}
              {kind === 'exponential' ? 'exponenciales' : 'Gamma'}
            </button>
          </form>
          {kind === 'gamma' && (
            <>
              <Notice>
                Los contadores son reales. El registro individual de propuestas requiere
                instrumentación autorizada del módulo Gamma.
              </Notice>
              <button
                className="button secondary"
                disabled={disabled}
                onClick={() => run.mutate({ kind, trace: true })}
              >
                Consultar trazado Gamma
              </button>
            </>
          )}
        </Panel>
        <Panel
          title={
            kind === 'exponential' ? 'Del uniforme al tiempo' : 'La distribución de los montos'
          }
          label={kind === 'exponential' ? 'Supervivencia S(t)' : 'Gamma(k, θ)'}
          className="primary-visual"
        >
          {d ? (
            <>
              {isExp && point ? (
                <>
                  <div className="metrics-row">
                    <Metric label="Uniforme U" value={fmt(point.uniforme, 8)} tone="fixed" />
                    <Metric
                      label="Tiempo T = −ln(U) / λ"
                      value={fmt(point.tiempo, 6)}
                      unit="años"
                    />
                  </div>
                  <Chart
                    title="Inversión de la supervivencia"
                    xLabel="Tiempo (años)"
                    yLabel="S(t)"
                    data={[
                      {
                        type: 'scatter',
                        x: d.x,
                        y: d.supervivencia,
                        name: 'Supervivencia',
                        line: { color: colors.fixed },
                      },
                      {
                        type: 'scatter',
                        mode: 'lines+markers',
                        x: [0, point.tiempo, point.tiempo],
                        y: [point.uniforme, point.uniforme, 0],
                        name: 'Transformación observada',
                        line: { color: colors.variable, dash: 'dash' },
                      },
                    ]}
                    table={{
                      headers: ['Paso', 'Uniforme', 'Tiempo (años)'],
                      rows: d.traza.slice(0, 100).map((p, i) => [i + 1, p.uniforme, p.tiempo]),
                    }}
                  />
                  <div className="playback">
                    <label>
                      Paso observado{' '}
                      <input
                        type="range"
                        min={0}
                        max={d.traza.length - 1}
                        value={step}
                        onChange={(e) => setStep(+e.target.value)}
                      />
                    </label>
                    <button
                      className="button secondary"
                      onClick={() => setStep((s) => Math.min(s + 1, d.traza.length - 1))}
                      disabled={step === d.traza.length - 1}
                    >
                      <StepForward size={17} aria-hidden="true" /> Siguiente transformación
                    </button>
                  </div>
                </>
              ) : (
                <>
                  <div className="metrics-row">
                    <Metric label="Propuestas" value={d.eficiencia?.propuestas ?? '—'} />
                    <Metric label="Aceptaciones" value={d.eficiencia?.aceptaciones ?? '—'} />
                    <Metric
                      label="Eficiencia empírica"
                      value={d.eficiencia ? percent(d.eficiencia.eficiencia_empirica) : '—'}
                      tone="variable"
                    />
                  </div>
                  <Chart
                    title="Muestra Gamma y densidad objetivo"
                    xLabel="Monto X (USD)"
                    yLabel="Densidad (USD⁻¹)"
                    data={[
                      {
                        type: 'histogram',
                        x: d.muestra,
                        histnorm: 'probability density',
                        name: 'Muestra real',
                        marker: { color: colors.variable },
                      },
                      {
                        type: 'scatter',
                        x: d.x,
                        y: d.densidad,
                        name: 'f(x) teórica',
                        line: { color: colors.fixed },
                      },
                      {
                        type: 'scatter',
                        x: d.x,
                        y: d.propuesta,
                        name: 'g(x) propuesta exponencial',
                        line: { color: colors.text, dash: 'dot' },
                      },
                      {
                        type: 'scatter',
                        x: d.x,
                        y: d.envolvente,
                        name: 'M g(x) envolvente',
                        line: { color: colors.danger, dash: 'dash' },
                      },
                    ]}
                    table={{
                      headers: ['Índice', 'Monto (USD)'],
                      rows: d.muestra.slice(0, 100).map((v, i) => [i + 1, v]),
                    }}
                  />
                  <p className="panel-note">
                    Constante M = {fmt(d.constante_m, 6)}. Eficiencia teórica ={' '}
                    {d.eficiencia?.eficiencia_teorica == null
                      ? 'No disponible'
                      : percent(d.eficiencia.eficiencia_teorica)}
                    .
                  </p>
                </>
              )}
            </>
          ) : (
            <Empty />
          )}
        </Panel>
      </div>
      <Feedback pending={run.isPending} error={run.error} />
      {run.data &&
        (run.data.semilla !== seed ||
          run.data.resultados.n !== samples ||
          (isExp
            ? run.data.configuracion.tasa_siniestros !== lambda
            : run.data.configuracion.gamma_forma !== shape ||
              run.data.configuracion.gamma_escala !== scale)) && (
          <Notice>
            Parámetros editados. Las gráficas conservan la configuración de la muestra anterior;
            genera otra muestra para aplicar los cambios.
          </Notice>
        )}
      {d && (
        <div className="two-col">
          <Panel title="Momentos y teoría" label="Comparación de la muestra">
            <div className="metrics-row">
              <Metric
                label="Media experimental"
                value={fmt(d.media_muestral, 5)}
                unit={isExp ? 'años' : 'USD'}
              />
              <Metric
                label="Media teórica"
                value={fmt(d.media_teorica, 5)}
                unit={isExp ? 'años' : 'USD'}
              />
              <Metric label="Error relativo de media" value={percent(d.error_relativo_media)} />
            </div>
            <div className="metrics-row">
              <Metric
                label="Varianza experimental"
                value={fmt(d.varianza_muestral, 6)}
                unit={isExp ? 'años²' : 'USD²'}
              />
              <Metric
                label="Varianza teórica"
                value={fmt(d.varianza_teorica, 6)}
                unit={isExp ? 'años²' : 'USD²'}
              />
            </div>
          </Panel>
          {isExp ? (
            <Panel title="Histograma experimental" label="Densidad normalizada">
              <Chart
                title="Muestras exponenciales frente a teoría"
                xLabel="Tiempo entre siniestros (años)"
                yLabel="Densidad (año⁻¹)"
                data={[
                  {
                    type: 'histogram',
                    x: d.muestra,
                    histnorm: 'probability density',
                    name: 'Muestra',
                    marker: { color: colors.fixed },
                  },
                  {
                    type: 'scatter',
                    x: d.x,
                    y: d.densidad,
                    name: 'Densidad teórica',
                    line: { color: colors.variable },
                  },
                ]}
              />
            </Panel>
          ) : (
            <Panel title="Qué significa aceptar" label="Método de rechazo">
              <p>
                Se propone un monto desde una distribución más sencilla y se evalúa el criterio con
                otro uniforme del LCG. Las propuestas rechazadas consumen números, pero no se
                incorporan a la muestra.
              </p>
              <Notice>
                Sin candidatos registrados por el motor, la interfaz no puede reconstruir una
                animación individual válida. La eficiencia agregada sí procede del algoritmo
                ejecutado.
              </Notice>
            </Panel>
          )}
        </div>
      )}
      <MetadataView data={run.data} />
    </>
  );
}
