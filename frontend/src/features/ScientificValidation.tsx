import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { api, type Validation } from '../api/client';
import { useLab } from '../stores/lab';
import { useRun } from '../hooks/queries';
import {
  Panel,
  Formula,
  NumberControl,
  Metric,
  Empty,
  Feedback,
  MetadataView,
  DataTable,
  Notice,
  fmt,
} from '../components/ui';
import { Link } from 'react-router-dom';

const hypotheses: Record<string, string> = {
  'Chi-cuadrado': 'Frecuencias compatibles con una uniforme en clases equiprobables.',
  'Kolmogorov-Smirnov': 'La distribución marginal es Uniforme(0,1).',
  Corridas: 'Orden de signos compatible con la hipótesis de independencia.',
};

export default function ScientificValidation() {
  const { seed, mode, set } = useLab();
  const [n, setN] = useState(1000);
  const [alpha, setAlpha] = useState(0.05);
  const run = useRun<Validation, { semilla: number; cantidad: number; alfa: number }>(
    'validation',
    api.validation,
  );
  const saved = useQuery({
    queryKey: ['validation-report', mode],
    queryFn: () => api.validationReport(mode),
    retry: false,
  });
  const data = mode === 'official' ? saved.data : (run.data ?? saved.data);
  return (
    <>
      <div className="validation-lead">
        <span className="validation-glyph" aria-hidden="true">
          H₀
        </span>
        <div>
          <h2>La evidencia tiene condiciones.</h2>
          <p>
            No rechazar una hipótesis nula significa que esta muestra no aporta evidencia suficiente
            para rechazarla al nivel elegido. No demuestra aleatoriedad absoluta.
          </p>
        </div>
      </div>
      <div className="lab-grid">
        <Panel title="Protocolo de contraste" label="LCG / 20 clases" className="controls-panel">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              run.mutate({ semilla: seed, cantidad: n, alfa: alpha });
            }}
          >
            <NumberControl
              label="Semilla"
              value={seed}
              min={1}
              max={2147483646}
              onChange={(v) => set({ seed: v })}
              disabled={mode === 'official'}
            />
            <NumberControl
              label="Tamaño de muestra"
              value={n}
              min={100}
              max={10000}
              onChange={setN}
              disabled={mode === 'official'}
            />
            <label className="control">
              Nivel de significancia α
              <select
                value={alpha}
                onChange={(e) => setAlpha(+e.target.value)}
                disabled={mode === 'official'}
              >
                <option value={0.05}>0,05</option>
                <option value={0.01}>0,01</option>
              </select>
            </label>
            <button className="button primary" disabled={run.isPending || mode === 'official'}>
              Ejecutar validaciones
            </button>
          </form>
          <Formula
            tex={String.raw`p_{\text{valor}}<\alpha\ \Rightarrow\ \text{rechazar }H_0`}
            explanation="La decisión depende del contraste, la muestra y el nivel de significancia prefijado."
          />
          <Feedback pending={run.isPending} error={run.error} />
          {saved.error && !data && <Notice error>{saved.error.message}</Notice>}
        </Panel>
        <Panel
          title="Informe de pruebas"
          label={
            data
              ? `${data.clasificacion} · N=${data.configuracion.muestra_validacion}`
              : 'Sin contrastes ejecutados'
          }
          className="primary-visual"
        >
          {data ? (
            <>
              <DataTable
                caption="Resultados estadísticos del LCG"
                headers={['Prueba', 'Hipótesis nula', 'Estadístico', 'Valor p', 'α', 'Decisión']}
                rows={data.resultados.map((r) => [
                  r.nombre,
                  hypotheses[r.nombre] ?? 'Consultar implementación del contraste.',
                  fmt(r.estadistico, 8),
                  fmt(r.p_valor, 8),
                  r.alfa,
                  r.decision,
                ])}
              />
              <div className="metrics-row">
                <Metric label="Semilla prefijada" value={data.semilla} />
                <Metric label="Pruebas ejecutadas" value={data.resultados.length} />
                <Metric
                  label="Nivel α utilizado"
                  value={data.resultados.length === 3 ? data.resultados[0]?.alfa : 'Por fila'}
                />
              </div>
            </>
          ) : (
            <Empty>
              Ejecuta los tres contrastes del módulo de aleatoriedad sobre una muestra reproducible.
            </Empty>
          )}
        </Panel>
      </div>
      <div className="two-col">
        <Panel title="Condiciones de interpretación" label="Método">
          <p>
            Chi-cuadrado exige al menos cinco observaciones esperadas por clase. Corridas excluye
            empates con la media y utiliza una aproximación normal bilateral con corrección de
            continuidad.
          </p>
          <Notice>
            Los contrastes exploran propiedades distintas. Aprobarlos no garantiza ausencia de todas
            las dependencias del LCG.
          </Notice>
        </Panel>
        <Panel title="Momentos y aceptación–rechazo" label="Validación de distribuciones">
          <p>
            El laboratorio de distribuciones compara media y varianza experimentales con sus
            momentos teóricos y expone los contadores reales de Gamma.
          </p>
          <Link to="/probability-models" className="text-link">
            Abrir comparación de histogramas y momentos
          </Link>
          <Notice>
            El error estándar de la varianza está pendiente de revisión científica y se omite de la
            API. El motor conserva su implementación original.
          </Notice>
        </Panel>
      </div>
      <MetadataView data={data} />
    </>
  );
}
